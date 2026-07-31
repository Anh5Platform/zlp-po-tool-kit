# MD, PDF, and DOCX Export

Use this mode only when the user says “export”, “lưu file”, “xuất file”, or explicitly requests MD/PDF/DOCX.

## Destination and names

Save files to the requester-approved directory. Use a workspace-relative `reports/` directory by default when no destination has been specified.

Use the same base name:

```text
YYYY-MM-DD_feature-eval-<slug>
```

Normalise `<slug>` to lowercase ASCII hyphen-case. Avoid customer identifiers, credentials, or confidential values in filenames.

If the requested location is unavailable or outside the permitted workspace, explain the constraint and request an approved alternative. Do not silently use another location.

## Full report structure

Create one content-equivalent report in all formats:

1. Executive Summary
2. Feature Framing
3. Viability Assessment
4. Evidence State
5. Historical Lessons
6. Material Risks
7. Blocking Questions
8. Recommendation

Add an unnumbered `Sources` appendix after Section 8.

Preserve `[Sx]` citations and evidence labels. A delivered report must not contain an Inference or Unknown viability verdict or P1.

## Markdown

- Use GitHub-flavoured Markdown.
- Use tables only when they improve comparison.
- Keep the source ledger compact.
- Do not use raw Confluence storage XML.

## PDF

Use the available PDF/document capability. If a deterministic local path is required:

1. render the Markdown as styled HTML;
2. use headless Chrome to print to PDF; and
3. inspect the rendered PDF for clipping, broken tables, missing Vietnamese glyphs, orphan headings, and page overflow.

Style:

- `#0066CC` headings and accents;
- clean white background;
- alternating light table rows;
- readable Vietnamese-capable sans-serif font;
- restrained professional visual identity without fabricating brand assets.

## DOCX

Use the available document capability or `python-docx`. Apply:

- Heading 1–3 styles;
- a clear title and generated date;
- repeated table headers where supported;
- light alternating row fill;
- adequate cell padding and column widths; and
- Vietnamese-capable body font.

Open or render the result to verify layout.

## Completion

Return clickable links to all three files and state any rendering limitation. Do not claim successful export until each file exists and has been inspected.
