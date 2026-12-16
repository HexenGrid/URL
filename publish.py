#!/usr/bin/env python3
"""Import URLs and publish signed HexenGird grid or application releases.

Requires Python 3.9+. Install `cryptography` for key generation and signing.

Commands:
  keygen                       Create private.pem and print its public JWK.
  import DATA_DIR FILES...     Replace list and metadata from URL text files.
  grid DATA_DIR VERSION        Write a numbered snapshot and version manifest.
  app HTML OUT_DIR URL         Publish a signed application update.

Never commit or share private.pem. See README.md for the full publishing workflow.
"""
import argparse, base64, datetime, hashlib, json, pathlib, re, shutil, sys
from urllib.parse import urlsplit, urlunsplit


def normalize(line):
    p = urlsplit(line.strip())
    if p.scheme.lower() not in ("http", "https") or not p.hostname or p.username or p.password:
        sys.exit(f"Not a valid http(s) URL: {line!r}")
    host = p.hostname.encode("idna").decode()
    if p.port and p.port != {"http": 80, "https": 443}[p.scheme.lower()]:
        host += f":{p.port}"
    path = "" if p.path in ("", "/") and not p.query else p.path or "/"
    return urlunsplit((p.scheme.lower(), host, path, p.query, ""))


def sign(path, keyfile):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    key = serialization.load_pem_private_key(pathlib.Path(keyfile).read_bytes(), None)
    r, s = utils.decode_dss_signature(key.sign(path.read_bytes(), ec.ECDSA(hashes.SHA256())))
    raw = r.to_bytes(32, "big") + s.to_bytes(32, "big")  # browser WebCrypto format
    path.with_name(path.name + ".sig").write_text(base64.b64encode(raw).decode())


def keygen(_):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    out = pathlib.Path("private.pem")
    if out.exists():
        sys.exit("private.pem already exists; not overwriting it.")
    key = ec.generate_private_key(ec.SECP256R1())
    out.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()))
    out.chmod(0o600)
    n = key.public_key().public_numbers()
    b64 = lambda i: base64.urlsafe_b64encode(i.to_bytes(32, "big")).decode().rstrip("=")
    print("Public key for hg-config:", json.dumps({"kty": "EC", "crv": "P-256", "x": b64(n.x), "y": b64(n.y)}))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def import_urls(a):
    root = pathlib.Path(a.data_dir)
    root.mkdir(parents=True, exist_ok=True)
    candidates = {}
    for name in a.files:
        path = pathlib.Path(name)
        if not path.is_file():
            sys.exit(f"Input file does not exist: {name}")
        for line in path.read_text("utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                u = normalize(line)
            except SystemExit as exc:
                print(f"warning: skipping invalid URL in {path.name}: {line}")
                continue
            p = urlsplit(u)
            item_id = p.query and dict(part.split("=", 1) for part in p.query.split("&") if "=" in part).get("id")
            key = item_id or u
            host = p.hostname or ""
            if "surge.sh" in host:
                rank = (0, u)
            elif "script.google.com" in host:
                rank = (1, u)
            elif "jsdelivr.net" in host:
                rank = (2, u)
            else:
                rank = (3, u)
            if key not in candidates or rank < candidates[key][0]:
                candidates[key] = (rank, u)

    urls = [item[1] for item in sorted(candidates.values(), key=lambda item: item[1])]
    if not urls:
        sys.exit("No valid URLs found.")

    meta_path = root / "metadata.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text("utf-8"))
        if meta.get("schemaVersion") != 1 or not isinstance(meta.get("entries"), list):
            sys.exit("metadata.json has an unsupported format.")
    else:
        meta = {"schemaVersion": 1, "entries": []}

    by_url = {normalize(e["url"]): e for e in meta["entries"] if isinstance(e, dict) and e.get("url")}
    entries = []
    for index, u in enumerate(urls, 1):
        if u in by_url:
            entries.append(by_url[u])
            continue
        p = urlsplit(u)
        item_id = dict(part.split("=", 1) for part in p.query.split("&") if "=" in part).get("id")
        entries.append({
            "id": f"site-{item_id}" if item_id else f"site-{index:04d}",
            "url": u,
            "title": f"Site {item_id}" if item_id else p.hostname,
            "categories": ["Unclassified"],
            "tags": ["imported"],
            "verification": "Unverified",
            "availability": "Unknown",
            "mobile": "Unknown",
            "contentRating": "Unrated",
        })

    (root / "list.txt").write_text("\n".join(urls) + "\n", "utf-8")
    meta["entries"] = entries
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", "utf-8")
    if not (root / "grid.json").exists():
        (root / "grid.json").write_text(json.dumps({
            "gridId": "official",
            "name": "Official",
            "maintainer": "neo.novo",
            "description": "Main directory",
        }, indent=2) + "\n", "utf-8")
    print(f"Imported {len(urls)} canonical URLs into {root}.")


def grid(a):
    root = pathlib.Path(a.data_dir)
    urls = [normalize(l) for l in (root / "list.txt").read_text("utf-8").splitlines() if l.strip()]
    if not urls:
        sys.exit("list.txt is empty.")
    urls = list(dict.fromkeys(urls))
    meta = json.loads((root / "metadata.json").read_text("utf-8"))
    seen_urls, seen_ids = set(), set()
    for e in meta["entries"]:
        e["url"] = normalize(e["url"])
        if e["url"] not in urls:
            sys.exit(f"metadata.json has a URL that is not in list.txt: {e['url']}")
        if not e.get("id") or e["id"] in seen_ids or e["url"] in seen_urls:
            sys.exit(f"Missing or duplicate id/URL in metadata: {e['url']}")
        seen_ids.add(e["id"])
        seen_urls.add(e["url"])
    for u in urls:
        if u not in seen_urls:
            print("warning: no metadata for", u)

    snaps = root / "snapshots"
    snaps.mkdir(exist_ok=True)
    number = 1 + max([int(p.name) for p in snaps.iterdir() if p.name.isdigit()], default=0)
    snap = snaps / f"{number:06d}"
    snap.mkdir()
    (root / "list.txt").write_text("\n".join(urls) + "\n", "utf-8")
    shutil.copy(root / "list.txt", snap / "list.txt")
    (snap / "metadata.json").write_text(json.dumps(meta, indent=2), "utf-8")

    info = json.loads((root / "grid.json").read_text("utf-8"))  # gridId, name, maintainer, description
    manifest = {
        "schemaVersion": 1, **info, "gridVersion": a.version,
        "releaseDate": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "files": {k: {"url": f"snapshots/{snap.name}/{f}", "sha256": digest(snap / f)}
                  for k, f in (("list", "list.txt"), ("metadata", "metadata.json"))},
    }
    out = root / "version.json"
    out.write_text(json.dumps(manifest, indent=2), "utf-8")
    if a.key:
        sign(out, a.key)
    elif (root / "version.json.sig").exists():
        (root / "version.json.sig").unlink()
    print(f"Published snapshot {snap.name} with {len(urls)} URLs.")


def app(a):
    html = pathlib.Path(a.html).read_text("utf-8")
    version = re.search(r'name="hg-version" content="(\d+\.\d+\.\d+)"', html).group(1)
    config = json.loads(re.search(r'id="hg-config">(.*?)</script>', html, re.S).group(1))
    if config["version"] != version:
        sys.exit("The meta hg-version and config version differ.")
    out = pathlib.Path(a.out_dir)
    release = out / "releases" / version
    release.mkdir(parents=True, exist_ok=False)  # releases are immutable; kept for rollback
    shutil.copy(a.html, release / "hexengird-hub.html")
    manifest = out / "update.json"
    manifest.write_text(json.dumps({
        "application": "HexenGird Hub", "latestVersion": version,
        "releaseDate": datetime.date.today().isoformat(), "download": a.url,
        "sha256": digest(release / "hexengird-hub.html"), "releaseNotes": a.note or [],
    }, indent=2), "utf-8")
    sign(manifest, a.key)
    print("Published application", version)


p = argparse.ArgumentParser()
sub = p.add_subparsers(required=True)
sub.add_parser("keygen").set_defaults(fn=keygen)
i = sub.add_parser("import")
i.add_argument("data_dir"), i.add_argument("files", nargs="+"), i.set_defaults(fn=import_urls)
g = sub.add_parser("grid")
g.add_argument("data_dir"), g.add_argument("version"), g.add_argument("--key"), g.set_defaults(fn=grid)
r = sub.add_parser("app")
r.add_argument("html"), r.add_argument("out_dir"), r.add_argument("url")
r.add_argument("--key", required=True), r.add_argument("--note", action="append"), r.set_defaults(fn=app)
args = p.parse_args()
args.fn(args)
