"""Normalize shadcn 0.10.7 raw-Markdown URLs on Windows."""

from pathlib import Path

from mkdocs.plugins import event_priority
from mkdocs.structure.files import File


@event_priority(-50)
def on_page_context(context, **kwargs):
    url = context.get("raw_markdown_url")
    if url:
        context["raw_markdown_url"] = url.replace("\\", "/")
    return context


def on_files(files, config):
    root = Path(config.config_file_path).resolve().parent
    source = root / "camps" / "camp-1" / "assets"
    if source.is_dir():
        for asset in sorted(source.iterdir()):
            if asset.is_file():
                files.append(File.generated(
                    config,
                    f"assets/camp1/{asset.name}",
                    abs_src_path=str(asset),
                ))
    return files
