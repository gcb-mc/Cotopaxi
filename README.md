# Cotopaxi

**Instrument. Trace. Diagnose. Evaluate. Govern.**

An independent AI agent observability and evaluation workshop for developers and platform engineers. It uses Microsoft Foundry, so you need an Azure subscription.

[Read the site](https://gcb-mc.github.io/Cotopaxi/) · [Foundry tracing guide](docs/guides/foundry-agent-tracing.md)

The workshop content is being rewritten.

## Build the website

For the tools checklist and step-by-step Windows preview instructions, see [Prerequisites & Setup](docs/prerequisites.md).

Python 3.12 is the CI reference:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-docs.txt
.\.venv\Scripts\python -m mkdocs build --strict
.\.venv\Scripts\python scripts\check_site.py
.\.venv\Scripts\python -m mkdocs serve
```

The static site uses MkDocs and shadcn, with a project-site base path `/Cotopaxi/`. Pull requests build and validate but cannot deploy. Pushes to `main` deploy with GitHub Pages Actions and scoped deployment permissions.

The shared top banner follows the sections in `mkdocs.yml`: Prerequisites, Guides, and Resources. Each links to its section's first page. Keep Prerequisites as a one-page section; `scripts/check_site.py` checks the banner order and destinations.

The shared footer in `overrides/templates/footer.html` adds the repository's GitHub issues link to every page while retaining theme attribution. The site checker verifies that each page includes the issue footer.

The pinned theme reads Git history, so a source checkout needs at least one commit before a strict build. A small `scripts/theme_urls.py` hook normalizes the theme's raw-Markdown download URLs on Windows without suppressing strict warnings.

See [contributing](CONTRIBUTING.md).

Inspired by [Azure-Samples/sherpa](https://github.com/Azure-Samples/sherpa); applicable Azure Samples MIT notices are retained. Original prose and visual treatment. Not an official Microsoft offering or climbing/safety guidance. [MIT license](LICENSE).
