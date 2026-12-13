"""Shared helpers for the static-site tests (stdlib only)."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
# Where GitHub Pages serves the site. The 404 page is shown at any missing address,
# however deep, so its links must be absolute (relative ones would resolve under that address).
SITE_URL = "https://bookchaowalit.github.io/rclone-homelab/"

# Elements that never have a closing tag.
VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "source", "track", "wbr",
}

URL_ATTRS = {"href", "src", "poster", "srcset"}

# Elements whose src attribute loads a file.
MEDIA = {"img", "script", "source", "video", "audio", "track", "iframe", "embed", "input"}


class Page(HTMLParser):
    """Collects what the tests need and checks that tags are balanced."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.errors: list[str] = []
        self.html_lang: str | None = None
        self.title = ""
        self.metas: list[dict[str, str]] = []
        self.links: list[str] = []  # href values of <a>
        self.assets: list[str] = []  # src/href of img, script, link
        self.ids: set[str] = set()
        self.duplicate_ids: list[str] = []
        self.h1_count = 0
        self.base_count = 0  # <base> changes how every relative URL resolves
        self.main_ids: list[str] = []  # id of each <main> element ("" when it has none)
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        # Browsers trim whitespace around URL attributes (not around ids or other values).
        a: dict[str, str] = {}
        for k, v in attrs:
            if k in a:  # a browser keeps the first one; flag it rather than guess
                self.errors.append(f"<{tag}> repeats the {k} attribute")
                continue
            a[k] = (v or "").strip(" \t\n\r\f") if k in URL_ATTRS else (v or "")
        if "id" in a:
            if a["id"] in self.ids:
                self.duplicate_ids.append(a["id"])
            self.ids.add(a["id"])
        if tag == "html":
            self.html_lang = a.get("lang")
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            self.metas.append(a)
        elif tag == "a" and "href" in a:
            self.links.append(a["href"])
        elif tag in MEDIA and "src" in a:
            self.assets.append(a["src"])
        elif tag == "link" and "href" in a:
            self.assets.append(a["href"])
        elif tag == "base":
            self.base_count += 1
        if tag == "video" and a.get("poster"):
            self.assets.append(a["poster"])
        if tag in ("img", "source") and a.get("srcset"):
            self.assets += srcset_urls(a["srcset"])
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "main":
            self.main_ids.append(a.get("id", ""))
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        # <tag/> form. In HTML the slash means nothing: <main/> opens a <main> that is never
        # closed. Only void elements and SVG/MathML content may be written this way.
        foreign = "svg" in self.stack or "math" in self.stack
        if tag not in VOID and not foreign:
            self.errors.append(f"<{tag}/> is not self-closing in HTML")
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unexpected </{tag}>, open: {self.stack}")
            return
        self.stack.pop()

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def srcset_urls(value: str) -> list[str]:
    """The URLs of a srcset, as the HTML spec splits it: each URL is a run of non-space
    characters (it may hold commas) ending a candidate when followed by a descriptor or comma;
    commas trailing the URL are separators, and a descriptor runs to the next comma."""
    urls, i = [], 0
    while i < len(value):
        while i < len(value) and (value[i].isspace() or value[i] == ","):
            i += 1
        start = i
        while i < len(value) and not value[i].isspace():
            i += 1
        url = value[start:i]
        if url.endswith(","):
            url = url.rstrip(",")
        else:
            while i < len(value) and value[i] != ",":  # skip the descriptor
                i += 1
        if url:
            urls.append(url)
    return urls


def parse(path: Path) -> Page:
    page = Page()
    page.feed(path.read_text(encoding="utf-8"))
    page.close()
    return page


def inside_site(target: Path) -> bool:
    """True when target is a published file of the site: under ROOT (a real path check, so a
    sibling folder such as ROOT + "-other" does not count) and not in a hidden folder like .github."""
    try:
        rel = target.resolve().relative_to(ROOT)
    except ValueError:
        return False
    return not any(part.startswith(".") for part in rel.parts)


def same_site_path(url: str) -> str | None:
    """For an absolute URL into this site (any scheme), its path relative to the site root
    ("" for the home page); None for any other URL."""
    site, parts = urlsplit(SITE_URL), urlsplit(url)
    if not parts.scheme or (parts.hostname or "") != site.hostname:
        return None
    if parts.port not in (None, {"https": 443, "http": 80}.get(parts.scheme.lower())):
        return None  # another port is another origin
    base = site.path.rstrip("/")
    if parts.path == base:
        return ""
    if not parts.path.startswith(base + "/"):
        return None
    return parts.path[len(base) + 1:]


def is_internal(url: str) -> bool:
    """A URL a browser resolves against the page: no scheme (so http:privacy.html is external)
    and not protocol-relative (//host/...)."""
    return not urlsplit(url).scheme and not url.startswith("//")


# Every published page, in subfolders too (not hidden folders, not the tests).
PAGES = sorted(
    p for p in ROOT.rglob("*.html") if inside_site(p) and p.relative_to(ROOT).parts[0] != "tests"
)
