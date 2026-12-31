# Product

<!-- impeccable:product-schema 1 -->

## Platform

web (static pages)

## Users

- The owner, as the only user of the rclone-homelab backup tool.
- Google's OAuth review, which needs a home page and a privacy policy at a public address before
  the tool may use the Google Drive API.

## Product Purpose

Give the owner's personal backup tool the public home page and privacy policy that Google requires
for an OAuth app, and say plainly what the tool can and cannot see.

Success: the pages are reachable, readable on a phone and a desktop, and the privacy policy matches
what the tool actually does (the `drive.file` scope only, encrypted uploads, data kept only in the
owner's own Drive).

## Positioning

Not a product for anyone else. The pages describe a personal tool and say that no one else can sign
up or use it.

## Operating Context

- Three static HTML files (`index.html`, `privacy.html`, `404.html`), no build step, no scripts, no
  tracking.
- The backup tool itself (rclone on the owner's home server, uploading to the owner's Google Drive)
  lives outside this repository.
- Hosted on GitHub Pages at https://bookchaowalit.github.io/rclone-homelab/ (a sub-path, so
  links between pages are relative).

## Capabilities and Constraints

- Home page: what the tool is and a link to the privacy policy.
- Privacy policy: the `drive.file` scope only; backups are encrypted on the owner's server before
  upload; data is not shared, sold, read by anyone, used for advertising or to train models; the
  sign-in token stays on the owner's server; how to revoke access at Google.
- A 404 page for unknown addresses.

## What it does not do

- No sign-up, accounts, forms or cookies.
- No access to any Drive file the tool did not create.
- No backups or rclone configuration in this repository.

## Acceptance criteria

A change is accepted when all of these hold. "Owner" marks what no check in this repository can
prove; the owner confirms it by reading.

| # | Criterion | Checked by |
|---|---|---|
| 1 | The home page links to the privacy policy, and the policy links back home | `tests/test_privacy.py`, `tests/test_links.py` |
| 2 | The policy names the `drive.file` scope and no other Drive scope | `tests/test_privacy.py` |
| 3 | The policy shows its last-updated date and its four sections: what is accessed, what is done with the data, where it is kept, how to remove access | `tests/test_privacy.py` |
| 4 | The policy says the data is not shared, sold, read by anyone or used for advertising, and links to Google's page for revoking access | `tests/test_privacy.py` |
| 5 | Every internal link and asset resolves, and external links use HTTPS | `tests/test_links.py` |
| 6 | The 404 page says there is no page at the address and links home by the full address | `tests/test_links.py` |
| 7 | Every page is well-formed, with a language, title, viewport, one `<h1>`, one `<main>` and a skip link | `tests/test_pages.py` |
| 8 | The home, privacy and 404 pages pass the shared design-floor check at 320, 375, 390, 768 and 1440 px | `design-floor` job in `ci.yml` |
| 9 | The shared security scan passes | `security.yml` |
| 10 | The policy matches what the backup tool really does, and its text changes only when the tool does | Owner |
| 11 | The pages have no scripts, forms, cookies or tracking | Owner |

## Status

Live pages for an owner-only tool. Checked in CI by stdlib tests (`tests/`), the shared
design-floor check and the shared security scan.
