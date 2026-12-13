"""The privacy policy is reachable from home and states what Google review needs to see."""

import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_parser import ROOT, VOID, parse  # noqa: E402

PRIVACY = ROOT / "privacy.html"


def text_of(path: Path) -> str:
    return visible_text(path.read_text(encoding="utf-8"))


def drive_scopes(html: str) -> set[str]:
    """Every Google Drive scope the visible text names: full scope URLs and any lowercase word
    "drive" or "drive.xxx" (prose says "Google Drive"). A trailing sentence dot is not part of
    the scope. The text is what a reader sees (see visible_text)."""
    text = visible_text(html)
    found = re.findall(r"googleapis\.com/auth/(drive[\w.]*)", text)
    found += re.findall(r"(?<![\w/.-])(drive(?:\.[a-z][\w.]*)?)(?![\w-])", text)
    return {s.rstrip(".") for s in found}


def style_hides(style: str) -> bool:
    """True when an inline style hides the element: the last display and visibility
    declarations win, as in CSS (display: none; display: block is shown)."""
    props: dict[str, str] = {}
    for decl in style.split(";"):
        name, _, value = decl.partition(":")
        value = re.sub(r"\s*!\s*important\s*$", "", value.strip().lower())
        props[name.strip().lower()] = value
    return props.get("display") == "none" or props.get("visibility") in ("hidden", "collapse")


class _Visible(HTMLParser):
    """Text a visitor sees: entities decoded; comments, <head>, <script>, <style>, <template>
    and elements marked hidden or display:none skipped (aria-hidden text is still seen); inline tags join their text
    (dri<wbr>ve is drive), other tags such as <br> or <p> break words."""

    SKIP = {"head", "script", "style", "template", "noscript"}
    INLINE = {
        "a", "abbr", "b", "bdi", "bdo", "cite", "code", "data", "dfn", "em", "i", "kbd",
        "mark", "q", "s", "samp", "small", "span", "strong", "sub", "sup", "time", "u",
        "var", "wbr",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.open: list[tuple[str, bool]] = []  # (tag, hides its content)
        self.h2: list[str] = []  # visible <h2> texts

    def _hidden(self) -> bool:
        return any(h for _, h in self.open)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        hides = (
            tag in self.SKIP
            or "hidden" in a
            or style_hides(a.get("style") or "")
        )
        if tag not in self.INLINE:
            self.parts.append(" ")
        if tag not in VOID:
            self.open.append((tag, bool(hides)))
        if tag == "h2" and not self._hidden():
            self.h2.append("")

    def handle_startendtag(self, tag, attrs):
        if tag not in self.INLINE:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        for i in range(len(self.open) - 1, -1, -1):
            if self.open[i][0] == tag:
                del self.open[i:]
                break
        if tag not in self.INLINE:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self._hidden():
            self.parts.append(data)
            if any(t == "h2" for t, _ in self.open) and self.h2:
                self.h2[-1] += data


def _visible(html: str) -> _Visible:
    p = _Visible()
    p.feed(html)
    p.close()
    return p


def visible_text(html: str) -> str:
    return re.sub(r"\s+", " ", "".join(_visible(html).parts))


def visible_h2(html: str) -> list[str]:
    return [re.sub(r"\s+", " ", h).strip() for h in _visible(html).h2]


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
            '<code aria-hidden="true">drive.readonly</code>',
            "<code>drive.readonly</code>",
            "drive.metadata.readonly",
            '<p style="display: none; display: block">drive.readonly</p>',
            "<code>drive&#46;readonly</code>",
            "https://www&#46;googleapis.com/auth/drive",
        ):
            with self.subTest(extra=extra):
                html = f"<p><code>drive.file</code> and {extra}</p>"
                self.assertNotEqual(drive_scopes(html), {"drive.file"})

    def test_scope_check_ignores_hidden_text(self):
        for html in (
            "<!-- <code>drive.file</code> --><p>Hi</p>",
            "<p hidden><code>drive.file</code></p>",
            '<p style="display: none">drive.file</p>',
            '<p style="display:block; visibility: hidden">drive.file</p>',
            '<p style="display: none !important">drive.file</p>',
            "<script>let s = 'drive.file'</script>",
        ):
            with self.subTest(html=html):
                self.assertEqual(drive_scopes(html), set())

    def test_required_sections(self):
        # Visible headings only: a section commented out or hidden does not count.
        headings = visible_h2(PRIVACY.read_text(encoding="utf-8"))
        self.assertEqual(
            headings,
            [
                "What it accesses",
                "What it does with the data",
                "Where data is kept",
                "Removing access",
            ],
        )

    def test_hidden_headings_do_not_count(self):
        html = "<h2>A</h2><!-- <h2>B</h2> --><h2 hidden>C</h2><div hidden><h2>D</h2></div>"
        self.assertEqual(visible_h2(html), ["A"])

    def test_states_no_sharing_or_selling(self):
        text = text_of(PRIVACY)
        self.assertIn("not shared with, sold to, or read by anyone", text)
        self.assertIn("not used for advertising", text)

    def test_links_to_google_revoke_page(self):
        self.assertIn("https://myaccount.google.com/permissions", parse(PRIVACY).links)


if __name__ == "__main__":
    unittest.main()
