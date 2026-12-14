"""Internal links and assets resolve; external links use HTTPS; 404 page leads home."""

import sys
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_parser import (  # noqa: E402
    PAGES,
    ROOT,
    SITE_URL,
    inside_site,
    is_internal,
    parse,
    same_site_path,
    srcset_urls,
)


def resolve(page_path: Path, url: str) -> tuple[Path | None, str]:
    """Return the file an internal URL points to (None for same-page) and its fragment,
    both percent-decoded as a browser does (logo%20dark.svg is the file "logo dark.svg")."""
    parts = urlsplit(url)
    path, fragment = unquote(parts.path), unquote(parts.fragment)
    if not path:
        return None, fragment
    return file_for(page_path, path), fragment


def file_for(page_path: Path, path: str) -> Path:
    """The file a decoded URL path points to, from page_path's folder ("/x" from the root)."""
    if path.startswith("/"):
        target = ROOT / path.lstrip("/")
    else:
        target = page_path.parent / path
    if target.is_dir() or path.endswith("/"):
        target = target / "index.html"
    return target.resolve()


class LinksTest(unittest.TestCase):
    def test_internal_links_resolve(self):
        for path in PAGES:
            page = parse(path)
            for url in filter(is_internal, page.links):
                with self.subTest(page=path.name, url=url):
                    target, fragment = resolve(path, url)
                    target_path = target or path.resolve()
                    self.assertTrue(inside_site(target_path), f"{url} leaves the site")
                    self.assertTrue(target_path.is_file(), f"{url} -> {target_path}")
                    if fragment:
                        self.assertIn(fragment, parse(target_path).ids)

    def test_no_base_element(self):
        # The checks here resolve URLs against the page's own address; <base> would change that.
        for path in PAGES:
            with self.subTest(page=path.name):
                self.assertEqual(parse(path).base_count, 0)

    def test_srcset_candidates_are_assets(self):
        from site_parser import Page

        page = Page()
        page.feed('<img src="a.png" srcset="a.png 1x, missing@2x.png 2x">')
        page.close()
        self.assertEqual(page.assets, ["a.png", "a.png", "missing@2x.png"])
        self.assertEqual(srcset_urls("a.png,b.png 2x"), ["a.png,b.png"])
        self.assertEqual(srcset_urls("a.png, b.png 2x,c.png"), ["a.png", "b.png", "c.png"])

    def test_media_sources_and_poster_are_assets(self):
        from site_parser import Page

        page = Page()
        page.feed('<video src="v.mp4" poster="p.jpg"><source src="v.webm"></video>')
        page.close()
        self.assertEqual(sorted(page.assets), ["p.jpg", "v.mp4", "v.webm"])

    def test_url_attributes_are_trimmed_like_a_browser(self):
        from site_parser import Page

        page = Page()
        page.feed('<a href=" /privacy.html\n">x</a>')
        page.close()
        self.assertEqual(page.links, ["/privacy.html"])  # then caught as not relative

    def test_scheme_urls_are_external(self):
        for url in ("http:privacy.html", "https://example.com/", "//cdn.example/x.js", "data:,x"):
            with self.subTest(url=url):
                self.assertFalse(is_internal(url))
        for url in ("privacy.html", "#main", "./", "a/b.png"):
            with self.subTest(url=url):
                self.assertTrue(is_internal(url))

    def test_same_site_path_is_not_parsed_again(self):
        rel = same_site_path(SITE_URL + "missing:index.html")
        self.assertEqual(file_for(ROOT / "index.html", rel), (ROOT / "missing:index.html").resolve())

    def test_resolve_percent_decodes(self):
        target, fragment = resolve(ROOT / "index.html", "logo%20dark.svg#caf%C3%A9")
        self.assertEqual(target, (ROOT / "logo dark.svg").resolve())
        self.assertEqual(fragment, "café")

    def test_assets_resolve(self):
        for path in PAGES:
            page = parse(path)
            for url in filter(is_internal, page.assets):
                with self.subTest(page=path.name, url=url):
                    target, _ = resolve(path, url)
                    self.assertIsNotNone(target)
                    # A file outside the site (e.g. ../shared/logo.svg) is not published.
                    self.assertTrue(inside_site(target), f"{url} leaves the site")
                    self.assertTrue(target.is_file(), f"missing asset {url}")

    def test_inside_site_is_a_path_check(self):
        # A sibling folder whose name starts with the site folder's name is outside it.
        self.assertFalse(inside_site(ROOT.parent / (ROOT.name + "-other") / "index.html"))
        self.assertFalse(inside_site(ROOT / ".." / "shared" / "logo.svg"))
        self.assertFalse(inside_site(ROOT / ".github" / "workflows" / "ci.yml"))
        self.assertTrue(inside_site(ROOT / "index.html"))

    def test_internal_urls_are_relative(self):
        # GitHub Pages serves the site under /rclone-homelab/, so "/x" would miss it, and a full
        # address of this site would skip the checks above. Only 404.html needs full addresses.
        for path in PAGES:
            page = parse(path)
            for url in page.links + page.assets:
                with self.subTest(page=path.name, url=url):
                    if is_internal(url):
                        self.assertFalse(url.startswith("/"), url)
                    elif path != ROOT / "404.html":
                        self.assertIsNone(same_site_path(url), f"use a relative link: {url}")

    def test_same_site_full_addresses_resolve(self):
        for path in PAGES:
            page = parse(path)
            for url in page.links + page.assets:
                rel = same_site_path(url)
                if rel is None:
                    continue
                with self.subTest(page=path.name, url=url):
                    parts = urlsplit(url)
                    self.assertEqual(parts.scheme, "https", url)
                    self.assertTrue(parts.hostname, f"no host: {url}")
                    # rel is already a path: parsing it as a URL again would read
                    # "missing:index.html" as a scheme.
                    target = file_for(ROOT / "index.html", unquote(rel) or "./")
                    self.assertTrue(inside_site(target), f"{url} leaves the site")
                    self.assertTrue(target.is_file(), f"{url} -> {target}")
                    if fragment := unquote(urlsplit(url).fragment):
                        self.assertIn(fragment, parse(target).ids)

    def test_same_site_path(self):
        self.assertEqual(same_site_path(SITE_URL), "")
        self.assertEqual(same_site_path(SITE_URL + "missing.html"), "missing.html")
        self.assertEqual(same_site_path("http://BOOKCHAOWALIT.github.io/rclone-homelab"), "")
        self.assertIsNone(same_site_path("https://bookchaowalit.github.io/rclone-homelab-x/"))
        self.assertIsNone(same_site_path("https://example.com/rclone-homelab/"))
        self.assertIsNone(same_site_path("https://bookchaowalit.github.io:444/rclone-homelab/"))
        self.assertEqual(same_site_path("https://bookchaowalit.github.io:443/rclone-homelab/"), "")
        self.assertIsNone(same_site_path("index.html"))

    def test_external_links_use_https(self):
        for path in PAGES:
            page = parse(path)
            for url in page.links + page.assets:
                if is_internal(url) or url.startswith(("mailto:", "tel:")):
                    continue
                with self.subTest(page=path.name, url=url):
                    parts = urlsplit(url)
                    self.assertEqual(parts.scheme, "https", url)
                    self.assertTrue(parts.hostname, f"no host: {url}")

    def test_every_page_but_home_links_home(self):
        for path in PAGES:
            if path in (ROOT / "index.html", ROOT / "404.html"):  # 404: see the test below
                continue
            with self.subTest(page=path.name):
                targets = {
                    resolve(path, u)[0] for u in parse(path).links if is_internal(u)
                }
                self.assertIn((ROOT / "index.html").resolve(), targets)

    def test_not_found_page_links_home_by_full_address(self):
        # GitHub Pages shows 404.html at any missing address, e.g. /rclone-homelab/a/b, where a
        # relative link would point under /rclone-homelab/a/. So every link on it but the skip
        # link must be absolute, and one must be the site's home. The same goes for assets
        # (a relative style.css would be fetched from /rclone-homelab/a/style.css).
        page = parse(ROOT / "404.html")
        self.assertIn(SITE_URL, page.links)
        for url in page.links + page.assets:
            with self.subTest(url=url):
                self.assertTrue(url.startswith(("#", "https://")), url)

    def test_not_found_page_says_so(self):
        text = (ROOT / "404.html").read_text(encoding="utf-8")
        self.assertIn("Page not found", parse(ROOT / "404.html").title)
        self.assertIn("no page at this address", text)


if __name__ == "__main__":
    unittest.main()
