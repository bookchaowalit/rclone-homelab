"""Every page is well-formed and has the basics a browser and a screen reader need."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_parser import PAGES, ROOT, parse  # noqa: E402


class PagesTest(unittest.TestCase):
    def test_expected_pages_exist(self):
        names = {p.relative_to(ROOT).as_posix() for p in PAGES}
        for required in ("index.html", "privacy.html", "404.html"):
            self.assertIn(required, names)

    def test_doctype(self):
        for path in PAGES:
            with self.subTest(page=path.name):
                head = path.read_text(encoding="utf-8").lstrip()[:15].lower()
                self.assertTrue(head.startswith("<!doctype html>"))

    def test_self_closing_non_void_is_an_error(self):
        from site_parser import Page

        page = Page()
        page.feed('<main id="main"/><br/><svg><path d="M0 0"/></svg>')
        page.close()
        self.assertEqual(page.errors, ["<main/> is not self-closing in HTML"])

    def test_tags_balanced(self):
        for path in PAGES:
            with self.subTest(page=path.name):
                page = parse(path)
                self.assertEqual(page.errors, [])
                self.assertEqual(page.stack, [], "unclosed tags")
                # A repeated id (e.g. a second id="main") would send anchors to the wrong element.
                self.assertEqual(page.duplicate_ids, [], "ids must be unique")

    def test_repeated_attribute_is_an_error(self):
        from site_parser import Page

        page = Page()
        page.feed('<a href="missing.html" href="privacy.html">x</a>')
        page.close()
        self.assertEqual(page.links, ["missing.html"])  # the one a browser follows
        self.assertEqual(page.errors, ["<a> repeats the href attribute"])

    def test_ids_are_not_trimmed(self):
        from site_parser import Page

        page = Page()
        page.feed('<main id="main "></main>')
        page.close()
        self.assertEqual(page.main_ids, ["main "])  # so the main-landmark check fails

    def test_lang_title_charset_viewport(self):
        for path in PAGES:
            with self.subTest(page=path.name):
                page = parse(path)
                self.assertEqual(page.html_lang, "en")
                self.assertTrue(page.title.strip(), "empty <title>")
                self.assertIn("rclone-homelab", page.title)
                self.assertTrue(
                    any(m.get("charset", "").lower() == "utf-8" for m in page.metas),
                    "missing <meta charset=utf-8>",
                )
                viewports = [m.get("content", "") for m in page.metas if m.get("name") == "viewport"]
                self.assertEqual(len(viewports), 1, "need exactly one viewport meta")
                self.assertIn("width=device-width", viewports[0])

    def test_one_h1_and_main_landmark(self):
        for path in PAGES:
            with self.subTest(page=path.name):
                page = parse(path)
                self.assertEqual(page.h1_count, 1)
                # A real <main> element, not just any element with id="main".
                self.assertEqual(page.main_ids, ["main"], "need exactly one <main id=\"main\">")

    def test_skip_link_targets_main(self):
        for path in PAGES:
            with self.subTest(page=path.name):
                page = parse(path)
                self.assertTrue(page.links, "no links")
                self.assertEqual(page.links[0], "#main", "first link should skip to content")

    def test_design_floor_routes_match_files(self):
        import json

        config = json.loads((ROOT / "design-floor.json").read_text(encoding="utf-8"))
        for route in config["routes"]:
            if isinstance(route, dict):
                self.assertEqual(route.get("status"), 404)
                continue
            target = "index.html" if route == "/" else route.lstrip("/")
            with self.subTest(route=route):
                self.assertTrue((ROOT / target).is_file())


if __name__ == "__main__":
    unittest.main()
