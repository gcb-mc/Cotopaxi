---
name: page-banners
description: Add or maintain original Cotopaxi page-content banners in the shadcn MkDocs site. Use for page headers, the Home hero, or consistent landing-page styling, not top navigation changes.
---

# Cotopaxi page banners

Use the site's existing `.expedition` and `.eyebrow` styling, not an external
template. Read `mkdocs.yml`, `docs/stylesheets/cotopaxi.css`, the target page,
and `.github/docs/scripts/check_site.py` before changing markup.

## Scope and structure

Home, Prerequisites, and Camp 1 are the initial banner pages. Do not roll
out banners to other pages unless requested. Keep their subject matter and
titles; the workshop remains instrument -> trace -> diagnose -> evaluate ->
govern.

The shadcn theme renders the page title in `#page-header` and removes the
leading Markdown H1 from content. Keep the existing Markdown title or title
frontmatter; do not insert another H1 into the banner or hide the TOC with
theme-specific options. Inspect generated HTML if the title behavior changes.

Home uses `class="expedition expedition-home"` and retains its existing H2
and anchor. Other selected pages use `class="expedition expedition-page"`.
For example, immediately after the existing title in `docs/prerequisites.md`:

```html
<div class="expedition expedition-page" markdown>
<p class="eyebrow">Workshop setup</p>

Prepare the locked Python environment and configure your Foundry project.
</div>
```

Use the actual page's introduction rather than duplicating it below the
banner. Keep a nonempty eyebrow paragraph and a useful summary paragraph.
The Home hero also has its existing descriptive H2. Do not confuse these
content wrappers with the Prerequisites / Camps / Guides / Resources topbar.

## Styling and links

- Use the Cotopaxi palette variables in `docs/stylesheets/cotopaxi.css`
  (`--cotopaxi-teal`, `--cotopaxi-rust`, and so on; listed in
  `.github/copilot-instructions.md`) rather than raw hex. Keep the original
  teal/rust palette, readable contrast in light and dark
  modes, visible focus, and reduced-motion behavior. Prefer shared CSS over
  inline styles. The Home hero has more space than the compact page banners.
- Preserve document order and existing heading IDs. Check narrow widths for
  wrapping rather than hiding or truncating content.
- Use Markdown-relative documentation links compatible with `/Cotopaxi/`.
  Raw HTML asset URLs resolve from the served page URL, not the Markdown file:
  a future local image on `/Cotopaxi/camps/camp-1/` would need a URL relative
  to that location. Confirm its generated target with the site checker.
- Do not add images, remote fonts, icon services, analytics, dependencies, or
  copied brand assets to make a text banner work.

## Verify

Clear a lab `UV_PROJECT_ENVIRONMENT` override before docs commands. Run the
strict build and then `.github/docs/scripts/check_site.py` using the `.github/docs/site` project.
If the approved banner rollout changes, update the checker's scoped page map
and focused tests together; do not weaken existing navigation/footer checks.

Preview Home and the changed pages at `/Cotopaxi/`. Check desktop and narrow
layouts, one article H1, existing heading anchors/TOC, contrast, keyboard focus,
and links. Stop a preview started only for this check.
