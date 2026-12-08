"""Check generated HTML links, anchors, assets and byte-exact downloads."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
BASE = "https://gcb-mc.github.io/Cotopaxi/"


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        for attribute in ("href", "src"):
            if attrs.get(attribute):
                self.links.append(attrs[attribute])


def main():
    pages = {}
    for path in SITE.rglob("*.html"):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        pages[path.resolve()] = page
    if not pages:
        raise ValueError("Build site before checking links")
    errors = []
    checked = 0
    for path, page in pages.items():
        relative = path.relative_to(SITE.resolve()).as_posix()
        for link in page.links:
            if link.startswith(("mailto:", "tel:", "data:", "javascript:")):
                continue
            url = urlsplit(urljoin(BASE + relative, link))
            if url.netloc != "gcb-mc.github.io":
                continue
            if not url.path.startswith("/Cotopaxi/"):
                errors.append(f"{relative}: escapes project base path: {link}")
                continue
            target = SITE / unquote(url.path.removeprefix("/Cotopaxi/"))
            if target.is_dir():
                target /= "index.html"
            target = target.resolve()
            if not target.is_relative_to(SITE.resolve()) or not target.is_file():
                errors.append(f"{relative}: missing target: {link}")
            elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                errors.append(f"{relative}: missing anchor: {link}")
            checked += 1
    downloads = list((ROOT / "docs" / "evidence").glob("*"))
    downloads += list((ROOT / "docs" / "worksheets").glob("*.txt"))
    for source in downloads:
        if source.suffix == ".md":
            continue
        target = SITE / source.relative_to(ROOT / "docs")
        if not target.is_file() or source.read_bytes() != target.read_bytes():
            errors.append(f"Download missing or altered: {source.name}")
    if errors:
        raise ValueError("\n".join(errors))
    print(f"PASS: {len(pages)} HTML pages, {checked} internal links/assets/anchors under /Cotopaxi/, and all source downloads byte-exact.")


if __name__ == "__main__":
    main()
