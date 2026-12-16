# HexenGird Hub 1.0.0

A single-file directory of external browser game sites. It does not host games.

## Run it
Upload `hexengird-hub.html` to any static host (GitHub Pages, Netlify, and so on), or open it locally.
With no grid configured it shows clearly labeled sample data.

## Publish your official grid
1. `pip install cryptography`, then `python publish.py keygen`. Keep `private.pem` offline and out of git.
2. Make a data folder with three files:
   - `list.txt`: one approved URL per line
   - `metadata.json`: `{"schemaVersion":1,"entries":[]}`
   - `grid.json`: `{"gridId":"official","name":"Official","maintainer":"YOUR NAME","description":"..."}`
3. `python publish.py grid DATA_FOLDER 2026.12.15.1 --key private.pem`
4. Host the folder over HTTPS with CORS allowed (GitHub raw and Pages both work).
5. In the `hg-config` block of the HTML, set the official grid's `manifestUrl` (ending in `version.json`)
   and paste the public key into `publicKey`.

Commit each release as one commit, so `version.json` and its snapshot go live together.
Publish through pull requests so two people cannot overwrite each other.

## Metadata record
Required: `id`, `url`. Optional: `title`, `description`, `categories[]`, `tags[]`, `technologies[]`,
`verification`, `availability`, `mobile`, `contentRating`, `added`, `updated`, `lastScanned`,
`scanHistory[]`, `communityReports[]`, `changes[]`, and
`compatibility: {score: 1-10, confidence, status: "Measured"|"Estimated", factors[]}`.

## Release an app update
Change the version in both the `hg-version` meta tag and `hg-config`, then:

    python publish.py app hexengird-hub.html RELEASE_REPO DOWNLOAD_URL --key private.pem --note "What changed"

Set `updateManifestUrl` (ending in `update.json`) and `updatePublicKey` in the HTML.

## Submissions (optional, needs a backend you run)
Set `submissionUrl`. The app sends `POST {"urls":[...]}` and expects `{"reference":"..."}`.
A submission record should hold: reference, urls, received time, status (queued, approved, rejected,
needs-info), reviewer and notes. The server must repeat all validation, rate-limit, and authenticate staff.

## Not included
- Staff dashboard, scanning service and submission backend. These need a server.
- Mirrors and provider (web filter) classifications. Left out on purpose: the project is for unblocked
  games, and these mainly serve getting past network filters.
- XLSX/PDF export, voting, analytics, public API.

## Browser limits
A page cannot overwrite its own file. Local copies download the new version; hosted copies reload after you deploy it.
