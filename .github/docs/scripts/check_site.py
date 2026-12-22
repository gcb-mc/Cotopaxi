"""Check generated HTML links, anchors, assets, navigation and page banners."""

from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
BASE = "https://gcb-mc.github.io/Cotopaxi/"
BANNER_PAGES = {
    "index.html": "expedition-home",
    "prerequisites/index.html": "expedition-page",
    "camps/camp-1/index.html": "expedition-page",
    "camps/camp-2/index.html": "expedition-page",
    "camps/camp-3/index.html": "expedition-page",
}
WAYPOINT_ANCHORS = [
    "waypoint-1-set-up-tracing-of-the-agent",
    "waypoint-2-view-telemetry-and-understand-traces",
    "waypoint-3-understand-evaluations",
    "waypoint-4-implement-the-fix-in-the-observability-process",
    "waypoint-5-validate-the-fix",
]


@dataclass
class Banner:
    classes: set[str]
    eyebrow: str = ""
    summary: str = ""
    heading: str = ""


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
        self.banners = []
        self.article_h1_count = 0
        self.in_article = False
        self.banner_depth = 0
        self.banner_text = None
        self.in_banner_heading = False
        self.waypoint_navs = []
        self.waypoint_nav = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set(attrs.get("class", "").split())
        if tag == "details" and "data-camp-waypoints" in attrs:
            self.waypoint_nav = []
            self.waypoint_navs.append(self.waypoint_nav)
        if tag == "a" and self.waypoint_nav is not None and attrs.get("href"):
            self.waypoint_nav.append(attrs["href"])
        if tag == "article":
            self.in_article = True
        if tag == "h1" and self.in_article:
            self.article_h1_count += 1
        if tag == "div" and self.in_article:
            if self.banner_depth:
                self.banner_depth += 1
            elif "expedition" in classes:
                self.banners.append(Banner(classes))
                self.banner_depth = 1
        if self.banner_depth:
            if tag == "p":
                self.banner_text = "eyebrow" if "eyebrow" in classes else "summary"
            if tag == "h2":
                self.in_banner_heading = True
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
        if self.banner_depth:
            banner = self.banners[-1]
            if self.banner_text:
                setattr(banner, self.banner_text, getattr(banner, self.banner_text) + data)
            if self.in_banner_heading:
                banner.heading += data
        if self.header_link is not None:
            self.header_link[1] += data
        if self.in_footer:
            self.footer_text += data

    def handle_endtag(self, tag):
        if tag == "details" and self.waypoint_nav is not None:
            self.waypoint_nav = None
        if tag == "p":
            self.banner_text = None
        if tag == "h2":
            self.in_banner_heading = False
        if tag == "div" and self.banner_depth:
            self.banner_depth -= 1
        if tag == "article":
            self.in_article = False
        if tag == "a" and self.header_link is not None:
            href, text = self.header_link
            self.header_links.append((href, " ".join(text.split())))
            self.header_link = None
        if tag == "header":
            self.in_header = False
        if tag == "footer":
            self.in_footer = False


def check_banners(relative, page):
    variant = BANNER_PAGES.get(relative)
    if variant is None:
        return []
    errors = []
    if page.article_h1_count != 1:
        errors.append(f"{relative}: expected one article page title")
    if len(page.banners) != 1:
        errors.append(f"{relative}: expected one page-content banner")
    else:
        banner = page.banners[0]
        variants = banner.classes & {"expedition-home", "expedition-page"}
        if variants != {variant}:
            errors.append(f"{relative}: incorrect page-content banner variant")
        if not banner.eyebrow.strip() or not banner.summary.strip():
            errors.append(f"{relative}: page-content banner needs an eyebrow and summary")
        if variant == "expedition-home" and not banner.heading.strip():
            errors.append(f"{relative}: Home hero needs its descriptive heading")
    return errors


def check_path_choices(relative, source):
    errors = []
    fence = None
    for number, line in enumerate(source.splitlines(), 1):
        line = line.lstrip()
        if fence:
            if re.fullmatch(re.escape(fence[0]) + "{" + str(len(fence)) + r",}\s*", line):
                fence = None
            continue
        match = re.match(r"`{3,}|~{3,}", line)
        if match:
            fence = match[0]
            continue
        declaration = re.match(
            r'(?:===\s+"|\*\*|#{1,6}\s+|(?:\?\?\?|\!\!\!)\+?\s+\S+\s+")'
            r"(?:Path|Method|Option)\s+(?:[A-Z]|\d+):",
            line,
        )
        if declaration and not re.match(r'^\?\?\?\s+path-[ab]\s+"', line):
            errors.append(
                f"{relative}:{number}: use Prerequisites path-a/path-b collapsibles "
                "for alternative paths, methods, and options"
            )
    return errors


def main():
    pages = {}
    for path in SITE.rglob("*.html"):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        pages[path.resolve()] = page
    if not pages:
        raise ValueError("Build site before checking links")
    errors = []
    for path in (ROOT / "docs").rglob("*.md"):
        errors.extend(
            check_path_choices(
                path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8")
            )
        )
    for relative in BANNER_PAGES:
        if (SITE / relative).resolve() not in pages:
            errors.append(f"{relative}: missing required banner page")
    checked = 0
    topbar = {
        "Prerequisites": "prerequisites/",
        "Camps": "camps/base-camp/",
        "Guides": "guides/foundry-agent-tracing/",
        "Resources": "resources/references/",
    }
    for path, page in pages.items():
        relative = path.relative_to(SITE.resolve()).as_posix()
        errors.extend(check_banners(relative, page))
        nav_count = 2 if relative.startswith("camps/") else 1
        if len(page.waypoint_navs) != nav_count:
            errors.append(f"{relative}: expected {nav_count} Camp 1 waypoint menus")
        for waypoint_nav in page.waypoint_navs:
            expected = [BASE + "camps/camp-1/"] + [
                BASE + "camps/camp-1/#" + anchor for anchor in WAYPOINT_ANCHORS
            ]
            actual = [urljoin(BASE + relative, href) for href in waypoint_nav]
            if actual != expected:
                errors.append(f"{relative}: incorrect Camp 1 waypoint links")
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
    if errors:
        raise ValueError("\n".join(errors))
    print(f"PASS: {len(pages)} HTML pages, {checked} internal links/assets/anchors under /Cotopaxi/.")


if __name__ == "__main__":
    main()
