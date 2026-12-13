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

## Status

Live pages for an owner-only tool. Checked in CI by stdlib tests (`tests/`) and the shared
design-floor check.
