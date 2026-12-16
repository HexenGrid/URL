# HexenGird Hub

HexenGird Hub is a static, single-file directory for external browser-game sites. It does not host games,
inspect their safety, or determine whether they are appropriate for a particular network. Follow the
rules of the network you use.

| Component | Current value |
|---|---|
| Application | `1.2.0` |
| Official grid | `2026.12.16.1` |
| Current official listings | 1,000 |
| Official manifest | <https://theneonovo.github.io/hexengird-data/version.json> |

The imported listings are marked **Unverified**, **Unknown**, and **Unclassified** until a maintainer
reviews them. A valid URL or signature is not an endorsement of the destination.

## Run the Hub

Open `hexengird-hub.html` locally, or upload it to a static HTTPS host. The page needs JavaScript.
If the official grid cannot be reached, the Hub reports the failure and uses a previously cached,
verified copy when one is available. Browser storage is not a backup.

The official grid is a separate static data bundle in [`hexengird-data/`](./hexengird-data/). To use a
different host, edit the official grid's `manifestUrl` in the `hg-config` JSON block in the HTML. The
manifest and its referenced files must be available over HTTPS with cross-origin reads (CORS) enabled.
Keep each release's `version.json`, `version.json.sig`, and `snapshots/` files together.

The official grid is a Git submodule. After cloning this repository, initialize it with:

```sh
git submodule update --init --recursive
```

## What visitors can do

- Search, sort, filter, and switch between card and table layouts.
- Open listings with shareable deep links, save searches, and pick a random match.
- Keep personal notes and tags, mark visited or pinned listings, hide and restore listings, and revisit recent items.
- Select multiple results to favorite, copy, export, or print them. Choose page size and compact card density.
- Export the current results as TXT, CSV, or JSON, and back up or restore personal workspace data.
- Add third-party grids by manifest URL. Custom grids are not reviewed by the Hub.
- Use dark or light themes, turn off the animated background, and restore the previous cached grid.
- Verify signed grid releases and, when configured, signed application updates.

Favorites, notes, tags, visit history, preferences, saved searches, and cached grid data are stored in the visitor's browser.
There is no account system or required application backend. The optional report, submission, and
application-update integrations require services or manifests that you operate.

## Import URL batches

From the repository root, pass one or more newline-delimited URL files to the importer:

```sh
python3 publish.py import hexengird-data links.txt more-links.txt
```

For filenames containing spaces, quote each path, for example:

```sh
python3 publish.py import hexengird-data "surge-100 (1).txt"
```

The importer normalizes HTTP(S) URLs, skips invalid lines with a warning, and removes duplicates.
For imported links that share an `id` query parameter, it keeps one URL, preferring a direct Surge
page, then Google Apps Script, then jsDelivr. It preserves metadata for an exact URL already in
`metadata.json`; new entries receive placeholder titles and unverified metadata.

**Import replaces `list.txt` and the metadata entry list with the URLs in the input files.** Back up
or include every listing you intend to keep. Review the resulting list and metadata before publishing;
do not treat imported entries as vetted or safe.

## Fetch website metadata

The optional `enrich` command fetches HTML metadata from a small batch of public pages. It reads
`title`, Open Graph and Twitter title/description, site name, author, language, keywords, canonical
URL, and favicon URL. It does not run JavaScript, fetch page assets, or decide whether a site is
safe or suitable.

Run it explicitly from the repository root:

```sh
python3 publish.py enrich hexengird-data --limit 30 --delay 1
```

By default it processes at most 30 URLs from `list.txt`, one at a time, with a one-second delay.
Use `--start 30` to continue with the next batch; each invocation is capped at 100 URLs. Page
requests have an eight-second timeout and a 512 KiB response limit. Non-HTML responses, credentials,
non-standard ports, and targets resolving to private or reserved addresses are rejected; redirects
are checked too. This command makes outbound requests only when you run it. Review the URLs first.

Existing curated titles and descriptions are preserved. Generated placeholder titles and missing
metadata are filled in; `--overwrite` opts into replacing existing descriptive fields. The command
records when and where metadata was fetched. Review its output and metadata changes before publishing.

## Maintain and publish the official grid

### Requirements and signing key

- Python 3.9 or newer.
- The `cryptography` package for key generation and signing:

  ```sh
  python3 -m pip install cryptography
  ```

Generate a P-256 signing key once:

```sh
python3 publish.py keygen
```

The command creates `private.pem` in the current directory and prints a public JWK. Keep the private
key offline or in a restricted secret store; never commit or share it. Put the matching public JWK
in the official grid's `publicKey` setting in `hg-config`. The key is needed to sign releases, not
to display the public grid.

If a key is lost or compromised, create a replacement and update the public key in the Hub at the
same time as publishing data signed by the replacement. Previously downloaded copies configured
with the old public key will reject the new signature until those copies are replaced.

### Data files

The data directory contains:

| File | Purpose |
|---|---|
| `list.txt` | One approved HTTP(S) URL per line. |
| `metadata.json` | `{"schemaVersion":1,"entries":[...]}`; each entry has a unique `id` and `url`. |
| `grid.json` | Grid identity: `gridId`, `name`, `maintainer`, and `description`. |
| `version.json` | Manifest for the current release, including file hashes and snapshot paths. |
| `version.json.sig` | Detached signature for `version.json`; generated when signing. |
| `snapshots/` | Immutable list and metadata files referenced by released manifests. |

Metadata may include `title`, `description`, `categories`, `tags`, `technologies`, `verification`,
`availability`, `mobile`, `contentRating`, dates, scan/report/change history, and
`compatibility` (`score` from 1–10, `confidence`, `status`, and `factors`). Only include claims
that have been reviewed and have evidence. Missing metadata is displayed as unknown or unassessed.

### Publish a grid release

After importing or editing the data, validate and publish a new version:

```sh
python3 publish.py grid hexengird-data 2026.12.16.2 --key private.pem
```

Use a new grid version for each release. The command normalizes and de-duplicates the list, checks
metadata IDs and URL membership, writes a new numbered snapshot, updates `version.json`, and signs
the manifest. It warns when a listed URL has no metadata. It does not scan or verify the destination
sites.

Publish the complete `hexengird-data/` tree to the configured data host in one change so that the
manifest and its snapshots are available together. If using GitHub Pages or another static host,
check that the manifest, signature, and snapshot files all load and that CORS permits the Hub to
read them. Never publish `private.pem`.

The complete publishing guide for this bundle is in [`hexengird-data/README.md`](./hexengird-data/README.md).

## Release an application update

Application updates are optional. `updateManifestUrl` enables checks; a matching `updatePublicKey`
is required to authenticate and stage a downloadable update. Update the version in both the
`hg-version` meta tag and the JSON `version` setting. Then publish to a fresh output directory:

```sh
python3 publish.py app hexengird-hub.html RELEASE_DIR \
  https://example.org/releases/1.2.1/hexengird-hub.html \
  --key private.pem --note "Describe the change"
```

The command writes an immutable `releases/<version>/hexengird-hub.html` file and a signed
`update.json`. Add `--note` more than once for multiple notes. Configure the matching public key
and the hosted `update.json` URL in the HTML. The browser verifies the signature, download hash,
application identity, and version before offering a download. A browser cannot overwrite the page
or its host; deploy the new HTML yourself.

## Optional integrations

| Setting in `hg-config` | Behavior |
|---|---|
| `reportUrl` | Opens a report link with the listing URL and report kind as query parameters. If empty, the Hub offers report text to copy. |
| `submissionUrl` | Enables the Submissions view and sends `POST {"urls":[...]}`. The service should return `{"reference":"..."}`. |
| `updateManifestUrl`, `updatePublicKey` | Enables signed application update checks. |

Submissions require a backend you operate. Validate input again on the server, rate-limit requests,
protect staff review actions, and do not trust client-side validation. The Hub repository does not
include a submission API, staff dashboard, or scanning service.

## Troubleshooting

| Symptom | Check |
|---|---|
| Grid cannot load | Confirm the manifest URL is HTTPS and reachable, and that CORS permits the page to read it. |
| Signature check fails | Confirm the manifest was signed with the private key matching the configured public JWK. |
| Integrity check fails | Publish the manifest and snapshot files from the same release; do not edit snapshot bytes after signing. |
| Old data appears | Use **Check now**. If the source is unavailable, the Hub may be showing its last verified cache. |
| No previous grid is available | A previous version is stored only after this browser has loaded both the old and new releases. |
| Application update cannot be downloaded | Confirm `updateManifestUrl` points to the manifest and `updatePublicKey` matches the key used to sign it. |
| Browser changes do not persist | IndexedDB may be unavailable, blocked, or cleared by the browser. |

## Project files

| Path | Purpose |
|---|---|
| [`hexengird-hub.html`](./hexengird-hub.html) | The complete static application and its `hg-config` block. |
| [`publish.py`](./publish.py) | Key generation, URL import, grid publishing, and app update publishing. |
| [`hexengird-data/`](./hexengird-data/) | Official grid data and release snapshots. |

## Tests

Run the publisher's focused tests with:

```sh
python3 -m unittest discover -s tests -v
```
