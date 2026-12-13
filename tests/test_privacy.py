"""The privacy policy is reachable from home and states what Google review needs to see."""

import html as html_lib
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_parser import ROOT, parse  # noqa: E402

PRIVACY = ROOT / "privacy.html"


def text_of(path: Path) -> str:
    raw = path.read_text(encoding="utf-8")
    raw = re.sub(r"<style.*?</style>", " ", raw, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw))


INLINE_TAG = r"</?(?:a|abbr|b|bdi|bdo|cite|code|data|dfn|em|i|kbd|mark|q|s|samp|small|span|strong|sub|sup|time|u|var|wbr)\b[^>]*>"


def drive_scopes(html: str) -> set[str]:
    """Every Google Drive scope the visible text names: full scope URLs and any lowercase word
    "drive" or "drive.xxx" (prose says "Google Drive"). A trailing sentence dot is not part of
    the scope. Comments, scripts and styles are dropped; inline tags are removed without a gap
    (so dri<wbr>ve reads as drive) and all others, such as <br> or <p>, become a space; then
    entities are decoded, to match what a reader sees."""
    html = re.sub(r"<!--.*?-->|<(script|style)\b.*?</\1>", " ", html, flags=re.DOTALL)
    html = re.sub(INLINE_TAG, "", html)
    text = html_lib.unescape(re.sub(r"<[^>]*>", " ", html))
    found = re.findall(r"googleapis\.com/auth/(drive[\w.]*)", text)
    found += re.findall(r"(?<![\w/.-])(drive(?:\.[a-z][\w.]*)?)(?![\w-])", text)
    return {s.rstrip(".") for s in found}


class PrivacyTest(unittest.TestCase):
    def test_home_links_to_privacy(self):
        self.assertIn("privacy.html", parse(ROOT / "index.html").links)

    def test_has_last_updated_date(self):
        match = re.search(r"Last updated: (\d{4}-\d{2}-\d{2})", text_of(PRIVACY))
        self.assertIsNotNone(match, "missing 'Last updated: YYYY-MM-DD'")

    def test_names_only_the_narrow_drive_scope(self):
        self.assertEqual(drive_scopes(PRIVACY.read_text(encoding="utf-8")), {"drive.file"})

    def test_scope_check_catches_broad_scopes(self):
        # The check above must fail when a broad scope is listed next to drive.file.
        for extra in (
            "https://www.googleapis.com/auth/drive.",
            "https://www.googleapis.com/auth/drive",
            "<code>drive</code>",
            '<code class="scope">drive</code>',
            "OAuth scopes: drive.file, drive",
            "<code>dri<wbr>ve.readonly</code>",
            "Scopes<br>drive",
            "<p>Scopes</p><p>drive</p>",
            "<code>drive.readonly</code>",
            "drive.metadata.readonly",
            "<code>drive&#46;readonly</code>",
            "https://www&#46;googleapis.com/auth/drive",
        ):
            with self.subTest(extra=extra):
                html = f"<p><code>drive.file</code> and {extra}</p>"
                self.assertNotEqual(drive_scopes(html), {"drive.file"})

    def test_scope_check_ignores_hidden_text(self):
        self.assertEqual(drive_scopes("<!-- <code>drive.file</code> --><p>Hi</p>"), set())

    def test_required_sections(self):
        headings = re.findall(r"<h2>(.*?)</h2>", PRIVACY.read_text(encoding="utf-8"))
        self.assertEqual(
            headings,
            [
                "What it accesses",
                "What it does with the data",
                "Where data is kept",
                "Removing access",
            ],
        )

    def test_states_no_sharing_or_selling(self):
        text = text_of(PRIVACY)
        self.assertIn("not shared with, sold to, or read by anyone", text)
        self.assertIn("not used for advertising", text)

    def test_links_to_google_revoke_page(self):
        self.assertIn("https://myaccount.google.com/permissions", parse(PRIVACY).links)


if __name__ == "__main__":
    unittest.main()
