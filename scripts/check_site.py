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
        self.header_links = []
        self.in_header = False
        self.header_link = None
        self.footer_links = []
        self.footer_text = ""
        self.in_footer = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "header":
            self.in_header = True
        if tag == "a" and self.in_header and attrs.get("href"):
            self.header_link = [attrs["href"], ""]
        if tag == "footer":
            self.in_footer = True
        if tag == "a" and self.in_footer and attrs.get("href"):
            self.footer_links.append(attrs["href"])
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        for attribute in ("href", "src"):
            if attrs.get(attribute):
                self.links.append(attrs[attribute])

    def handle_data(self, data):
        if self.header_link is not None:
            self.header_link[1] += data
        if self.in_footer:
            self.footer_text += data

    def handle_endtag(self, tag):
        if tag == "a" and self.header_link is not None:
            href, text = self.header_link
            self.header_links.append((href, " ".join(text.split())))
            self.header_link = None
        if tag == "header":
            self.in_header = False
        if tag == "footer":
            self.in_footer = False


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
    topbar = {
        "Prerequisites": "prerequisites/",
        "The Journey": "camps/base-camp/",
        "Field Kit": "evidence/",
        "Resources": "resources/architecture/",
    }
    for path, page in pages.items():
        relative = path.relative_to(SITE.resolve()).as_posix()
        if (
            "Questions or issues? Open an issue on GitHub."
            not in " ".join(page.footer_text.split())
            or "https://github.com/gcb-mc/Cotopaxi/issues" not in page.footer_links
        ):
            errors.append(f"{relative}: missing repository issue footer")
        labels = [text for _, text in page.header_links]
        if "Prerequisites" not in labels:
            errors.append(f"{relative}: missing Prerequisites top-banner link")
        else:
            start = labels.index("Prerequisites")
            banner_links = page.header_links[start:start + len(topbar)]
            if [text for _, text in banner_links] != list(topbar):
                errors.append(f"{relative}: incorrect top-banner link order")
            for href, text in banner_links:
                if text in topbar and urljoin(BASE + relative, href) != BASE + topbar[text]:
                    errors.append(f"{relative}: incorrect {text} top-banner target: {href}")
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
