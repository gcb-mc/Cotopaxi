import pytest

from check_site import Page, check_banners


def parse(content):
    page = Page()
    page.feed(content)
    page.close()
    return page


def banner(variant="expedition-page", eyebrow="Workshop setup", summary="Synthetic example."):
    return (
        f'<div class="expedition {variant}"><p class="eyebrow">{eyebrow}</p>'
        f"<p>{summary}</p></div>"
    )


@pytest.mark.parametrize(
    ("relative", "content"),
    [
        ("prerequisites/index.html", banner(summary="Prepare <strong>uv</strong> locally.")),
        ("camps/base-camp/index.html", banner(eyebrow="Observability fundamentals")),
        (
            "index.html",
            '<div class="expedition expedition-home"><p class="eyebrow">Evidence first</p>'
            '<h2 id="evidence">Better evidence.<a href="#evidence">Link</a></h2>'
            "<p>Trace the synthetic request.</p></div>",
        ),
    ],
)
def test_scoped_banner_preserves_theme_title_and_content_anchor(relative, content):
    page = parse(f"<article><div><h1>Page title</h1></div>{content}</article>")

    assert check_banners(relative, page) == []
    if relative == "index.html":
        assert "evidence" in page.ids
        assert "#evidence" in page.links


@pytest.mark.parametrize(
    ("content", "error"),
    [
        ("", "expected one page-content banner"),
        (banner() + banner(), "expected one page-content banner"),
        (banner("expedition-home"), "incorrect page-content banner variant"),
        (banner("expedition-page expedition-home"), "incorrect page-content banner variant"),
        (banner(eyebrow=" "), "needs an eyebrow and summary"),
        (banner(summary=" "), "needs an eyebrow and summary"),
        (banner() + "<h1>Duplicate title</h1>", "expected one article page title"),
    ],
)
def test_missing_or_malformed_scoped_banner_is_rejected(content, error):
    page = parse(f"<article><h1>Page title</h1>{content}</article>")

    assert any(error in message for message in check_banners("prerequisites/index.html", page))


def test_navigation_or_footer_banner_cannot_replace_content_banner():
    page = parse(
        f"<header>{banner()}</header><article><h1>Page title</h1></article>"
        f"<footer>{banner()}</footer>"
    )

    assert any(
        "expected one page-content banner" in message
        for message in check_banners("prerequisites/index.html", page)
    )


def test_home_requires_descriptive_heading():
    page = parse(f"<article><h1>Cotopaxi</h1>{banner('expedition-home')}</article>")

    assert any("Home hero needs" in message for message in check_banners("index.html", page))


def test_page_outside_rollout_does_not_require_banner():
    page = parse("<article><h1>References</h1><p>Synthetic example.</p></article>")

    assert check_banners("resources/references/index.html", page) == []
