"""Normalize shadcn 0.10.7 raw-Markdown URLs on Windows."""

from mkdocs.plugins import event_priority


@event_priority(-50)
def on_page_context(context, **kwargs):
    url = context.get("raw_markdown_url")
    if url:
        context["raw_markdown_url"] = url.replace("\\", "/")
    return context
