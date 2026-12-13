"""Internal links and assets resolve; external links use HTTPS; 404 page leads home."""

import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_parser import PAGES, ROOT, is_internal, parse  # noqa: E402


def resolve(page_path: Path, url: str) -> tuple[Path | None, str]:
    """Return the file an internal URL points to (None for same-page) and its fragment."""
    parts = urlsplit(url)
    if not parts.path:
        return None, parts.fragment
    if parts.path.startswith("/"):
        target = ROOT / parts.path.lstrip("/")
    else:
        target = page_path.parent / parts.path
    if target.is_dir() or parts.path.endswith("/"):
        target = target / "index.html"
    return target.resolve(), parts.fragment


class LinksTest(unittest.TestCase):
    def test_internal_links_resolve(self):
        for path in PAGES:
            page = parse(path)
            for url in filter(is_internal, page.links):
                with self.subTest(page=path.name, url=url):
                    target, fragment = resolve(path, url)
                    target_path = target or path.resolve()
                    self.assertTrue(target_path.is_file(), f"{url} -> {target_path}")
                    self.assertTrue(
                        str(target_path).startswith(str(ROOT)), "link leaves the site"
                    )
                    if fragment:
                        self.assertIn(fragment, parse(target_path).ids)

    def test_assets_resolve(self):
        for path in PAGES:
            page = parse(path)
            for url in filter(is_internal, page.assets):
                with self.subTest(page=path.name, url=url):
                    target, _ = resolve(path, url)
                    self.assertIsNotNone(target)
                    self.assertTrue(target.is_file(), f"missing asset {url}")

    def test_internal_urls_are_relative(self):
        # GitHub Pages serves the site under /rclone-homelab/, so "/x" would miss it.
        for path in PAGES:
            page = parse(path)
            for url in filter(is_internal, page.links + page.assets):
                with self.subTest(page=path.name, url=url):
                    self.assertFalse(url.startswith("/"), url)

    def test_external_links_use_https(self):
        for path in PAGES:
            page = parse(path)
            for url in page.links + page.assets:
                if is_internal(url) or url.startswith(("mailto:", "tel:")):
                    continue
                with self.subTest(page=path.name, url=url):
                    self.assertTrue(url.startswith("https://"), url)

    def test_every_page_but_home_links_home(self):
        for path in PAGES:
            if path.name == "index.html":
                continue
            with self.subTest(page=path.name):
                targets = {
                    resolve(path, u)[0] for u in parse(path).links if is_internal(u)
                }
                self.assertIn((ROOT / "index.html").resolve(), targets)

    def test_not_found_page_says_so(self):
        text = (ROOT / "404.html").read_text(encoding="utf-8")
        self.assertIn("Page not found", parse(ROOT / "404.html").title)
        self.assertIn("no page at this address", text)


if __name__ == "__main__":
    unittest.main()
