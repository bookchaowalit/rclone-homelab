# rclone-homelab

The public pages of rclone-homelab, a personal, single-user backup tool. It runs
[rclone](https://rclone.org/) on the owner's home server to copy encrypted backups of the owner's
own computers to the owner's own Google Drive. It is not a public service; no one else can sign up
or use it.

This repository holds only the static site Google asks for when the tool signs in with OAuth,
served by GitHub Pages at https://bookchaowalit.github.io/rclone-homelab/:

| File | What it is |
|---|---|
| `index.html` | Home page: what the tool is, link to the privacy policy |
| `privacy.html` | Privacy policy: the `drive.file` scope, what is done with the data, where it is kept, how to revoke access |
| `404.html` | Page shown for an unknown address |
| `design-floor.json` | Routes and widths for the shared design-floor check |

The backup jobs and rclone config themselves are not in this repository.

## Run locally

No build step. Serve the folder and open it:

```sh
python3 -m http.server 8000
```

## Tests

Stdlib only, no install needed:

```sh
python3 -m unittest discover -s tests -v
```

They check that every page parses with balanced tags and has `lang`, a title, charset and a
viewport meta and one `<main>`; that internal links, anchors and assets resolve to files inside the site
and are relative (the site lives under a sub-path); that the 404 page links home by its full address
(it is shown at any missing address, however deep); and that the privacy policy is linked from home,
names only the `drive.file` scope and keeps its required sections.

## CI

`.github/workflows/ci.yml` runs the tests and the shared design-floor check
(`bookchaowalit/platform-ci-workflows`) on every pull request and on `main`.

`.github/workflows/security.yml` runs the shared security scan from the same repository on every
pull request, on `main` and once a week.

What a change must meet is listed under "Acceptance criteria" in [PRODUCT.md](PRODUCT.md).
