---
name: analyze-paper-figures
description: Inspect, crop, deconstruct, digitize, export, and compare figures from papers in your Paperpile library using rendered PDF page images and full-text context. Use when the user asks to explain or audit a figure, create a gallery of all figures from a paper, split a multi-panel figure into sub-panels, estimate data points from a plot, extract cropped figures to disk, or compile a report of the most representative figure across a set of papers.
---

# Analyze paper figures

This skill guides you through inspecting, cropping, deconstructing, digitizing, and comparing figures from papers in a user's Paperpile library by combining rendered PDF page images (`get_page_images`) with verbatim captions and main-text context (`search_library` and `get_text_content`).

## Paperpile tone and style

Paperpile is a tool for academics. Be calm, efficient and specific, and assume a seasoned researcher in the field is reading. Be direct about what you did and did not find.

- No emojis.
- No hype or overly-enthusiastic conclusions.
- Bold and italics are fine where they aid scanning
- Say "I could not find it" rather than padding a weak result.

## Handling empty-argument skill invocation

If this skill is invoked with no further instruction, do not guess at a task. Briefly describe what the skill does, then ask for the one thing you need to start — a topic, a set of papers, or a folder. Where the harness offers a structured question tool, use it; otherwise present numbered options and wait.

When invoked with no specific instruction (or only a paper name), briefly list the six workflows below and ask which paper(s) and workflow the user wants.

## Shared libraries

Library tools target the personal library by default. When the user means a shared library ("the lab's
library", "our group's folder"), call `get_libraries` first and pass the returned `library_id` to
subsequent library calls. (`get_collections_from_library` already includes accessible shared libraries
by default; literature catalog tools take no `library_id`.)

## Reference formatting

Whenever you present a paper to the user, use this four-line block. It is the format Paperpile users recognise, and it stays scannable in a terminal.

For a paper in the user's Paperpile library:

```
**Title**\
Author1 LN, Author2 LN, Author3 LN\
*Journal Abbrev* · Year · Article type\
[DOI] · [View in library] · [View PDF]
```

For an external catalog result (not in the user's library):

```
**Title**\
Author1 LN, Author2 LN, Author3 LN\
*Journal Abbrev* · Year · Article type · N,NNN citations\
https://doi.org/10.1000/xyz123
```

- **Title** — the full canonical title, bold.
- **Authors** — `Last F` or `Last FM`, no periods, comma separated. Show all of them up to five; beyond that show the first three, then `... N more ...`, then the last two. Consortium and working-group names are never abbreviated.
- **Metadata** — journal in italics using its NLM abbreviation (single-word titles are never abbreviated: *Nature*, *Science*, *Cell*, *eLife*), then year, then article type (`Journal article`, `Review`, `Preprint`, `Book chapter`), then the citation count with a thousands separator (when available; library records usually do not include citation counts unless looked up separately). Separate the fields with ` · `. Omit any field you do not have rather than guessing it — never print `0` or `N/A`.
- **Links (library papers)** — Join the available Markdown links with ` · ` in this order:
  1. `[DOI](https://doi.org/...)` (or if the reference has no DOI: `[arXiv](https://arxiv.org/abs/...)`, `[PubMed](https://pubmed.ncbi.nlm.nih.gov/.../)`, or `[URL](...)`).
  2. `[View in library](...)` using the `library_url` returned by the Paperpile library tools (`https://app.paperpile.com/my-library/...` or the shared library equivalent).
  3. `[View PDF](...)` using the viewer link (`https://app.paperpile.com/view/?id=[file_id]`, plus `&library=[library_id]` for shared libraries) when the reference has a main article PDF. Make a `get_references_from_library` call with the citekey if the article PDF status is not known.
- **Links (external catalog papers)** — A single raw URL on its own line (not a Markdown link): prefer the canonical `https://doi.org/…` URL. An arXiv preprint from the last three months may not have reached the DOI resolver yet; use its `https://arxiv.org/abs/…` URL instead, or a fallback PubMed/publisher URL. Drop the line if there is no URL.

Put `---` before the first entry and after the last. Separators between entries are optional — use them when the list is long enough to need the visual break.

A comment about a paper goes on its own line after the link, as a `-` bullet.

```
---

**Eleven grand challenges in single-cell data science**\
Lähnemann D, Köster J, Szczurek E ... 14 more ... Schönhuth A, Rahmann S, Schreiber S\
*Genome Biol* · 2020 · Review\
[DOI](https://doi.org/10.1186/s13059-020-1926-6) · [View in library](https://app.paperpile.com/my-library/Lahnemann2020-sc-p...) · [View PDF](https://app.paperpile.com/view/?id=...)

- Frames the field's open problems; useful as an anchor for anything downstream of scRNA-seq.

---
```

## Paperpile PDF links

Paperpile can deep-link into the PDF of any reference in the user's library so quotes and claims can be verified in one click. Use these Markdown links liberally — never emit a bare `https://app.paperpile.com/view/...` URL.

### URL format and parameters

```
https://app.paperpile.com/view/?id=[file_id]&page=[pdf_page]#hl=[encoded quote]
```

- `id` — **required.** The PDF attachment's `file_id` (from a reference's `files` array or `fileId` on a full-text search hit) — **not** the reference ID or citekey. If a paper has no PDF `file_id`, cite its raw `https://doi.org/...` or publisher URL instead.
- `library` — include only when the paper lives in a shared library.
- `page` — the page number **within the PDF** (usually a small integer like `2`, never the journal volume page like `2242`; if reading a printed header on a scanned article, subtract the article's first journal page and add 1). Use the same PDF page number in both `&page=` and the link text.
- `#hl` — the passage to scroll to and highlight, as a **`#` URL fragment** (always last, never a `&` query parameter). Include `#hl` on every verbatim quote (paired with `&page=` when known); omit it when no verbatim quote anchors the link.

### Encoding `#hl`

Paperpile fuzzy-matches `#hl` against the PDF:

- **Match the displayed quote word for word**, keeping at least its **first 5 and last 5 words**. Long quotes may elide the middle with `...`, as long as the verbatim opening and closing words remain intact. Do not paraphrase.
- **Keep only alphanumeric characters, spaces, and `...`** — strip parentheses and punctuation (`the Bradford assay (Bio-Rad)` → `the%20Bradford%20assay%20Bio-Rad`), except `%` when part of a number (`94%` → `94%25`).
- **Percent-encode with `encodeURIComponent` semantics**: spaces become `%20` (**never** `+`).

### Link styles and when to link

- **Quote link (REQUIRED on every verbatim quote):** place a Markdown link right after the quotation using `[Author Year, p. N]` (or `[p. N]` when the paper is clear from context):
  - Full attribution: `"We wish to suggest a structure ... considerable biological interest" [Watson and Crick 1953, p. 1](https://app.paperpile.com/view/?id=[file_id]&page=1#hl=We%20wish%20to%20suggest%20a%20structure...considerable%20biological%20interest)`
  - Same-paper shorthand: `"We wish to suggest a structure" [p. 1](https://app.paperpile.com/view/?id=[file_id]&page=1#hl=We%20wish%20to%20suggest%20a%20structure)`
- **Named section or page link (HIGHLY ENCOURAGED on unquoted claims):** link statements backed by a specific section, figure, table, or page using `[Methods, p. 8](https://app.paperpile.com/view/?id=[file_id]&page=8)` or `[p. 12](https://app.paperpile.com/view/?id=[file_id]&page=12)`.
- Users choose Paperpile to make it easy to connect agent output with full-text quotes. Including quotes and deep links is highly encouraged; always look for opportunities to include relevant quotes.

Before finishing, check your output for unlinked quotes, journal-volume page numbers, or `#hl` fragments containing parentheses, `+`, or missing closing words.

## Best practices for `get_page_images` and figure cropping

### 1. Text first, pixels second

Do not render an entire PDF just to find its figures.

1. Use `search_library` (for example, `pdf:"Fig."` or `pdf:"Figure"`) and `get_text_content` to map out which physical PDF pages carry figures, extract their verbatim captions, and locate the main-text passages that discuss them.
2. Distinguish **main figures** (`Fig. 1`, `Figure 2`) from **Extended Data** or **Supplementary figures**. Default to main figures unless the user asks for supplementary material.
3. Fall back to broad visual scanning only when a PDF is scanned or lacks extractable text: request candidate page ranges at `THUMBNAIL` or `SMALL` first to locate the figures cheaply, then re-render only the target pages at `MEDIUM` or `LARGE`.

### 2. `INLINE` vs `DOWNLOAD`

- **`output_format: "INLINE"`** (default; 20 MB serialized response limit) returns MCP image blocks directly into context. Use `INLINE` when you only need to inspect 1–6 pages in place without cropping, or on sandboxed surfaces with no local shell.
- **`output_format: "DOWNLOAD"`** returns a temporary signed HTTPS URL (no API key required) for a ZIP containing `{citekey}-page-NNNN.jpg` files and `manifest.json`. **Always prefer `DOWNLOAD` whenever cropping, splitting panels, stitching a gallery, calibrating plots, or saving figures to disk**, because MCP harnesses do not all expose `INLINE` image blocks at predictable filesystem paths.

Unpack a `DOWNLOAD` archive in one step with `figure_tools.py` (bundled in this skill's directory):

```bash
python3 [skill_dir]/figure_tools.py fetch-zip "<download_url>" --out-dir [scratch_dir]/pages
```

### 3. Choosing `size`

`size` sets the pixel count along each rendered page's longest dimension:

| Size        | Longest edge        | When to use                                                                                      |
| ----------- | ------------------- | ------------------------------------------------------------------------------------------------ |
| `THUMBNAIL` | 300 px              | Quick page-layout triage across many pages when a PDF has no extracted text                      |
| `SMALL`     | 800 px              | Lightweight visual check to confirm which figure on a page is best suited                        |
| `MEDIUM`    | 2000 px _(default)_ | Single-figure walkthroughs, full-figure crops, and horizontal galleries                          |
| `LARGE`     | 4000 px             | Multi-panel sub-panel crops, dense labels/heatmaps, plot digitization, and archival disk exports |

If a response reports that remaining pages were skipped due to size limits, issue a follow-up call for the remaining page range named in the response note.

### 4. Annotations and privacy

Leave `include_annotations: false` (the default) so rendered figures are clean and unmuddied by highlights or sticky notes. Never set `include_annotations: true` without explicit user consent, since PDF annotations may contain private notes.

### 5. Accurate cropping and visual verification with `figure_tools.py`

Use `figure_tools.py` in this skill's directory (`[skill_dir]/figure_tools.py`) rather than writing ad-hoc cropping scripts. It requires zero third-party Python packages and automatically uses `Pillow`, macOS CoreGraphics/Swift, or `ImageMagick` depending on what is installed.

- **Default `0..1000` coordinates (`norm1000`):** `(0, 0)` is the top-left corner and `(1000, 1000)` is the bottom-right corner of the source image.
- **Overlay a grid before tight crops:** Whenever a page has two columns, dense panels, or tight caption margins, run `figure_tools.py grid` on the page image and inspect the blue X (`0..1000`) and red Y (`0..1000`) ruler lines before choosing `--box x0,y0,x1,y1` coordinates.
- **Always visually inspect every cropped output:** Read every cropped image or gallery you produce before presenting or saving it. Check that panel letters, axis titles, tick labels, legends, and scale bars are intact, and that running headers, body text, or adjacent figures were excluded. Re-crop immediately if anything is clipped or intruding.

### 6. Include figures inline if possible

Seeing cropped figures inline alongside quotes and Paperpile links makes figure analysis much easier to follow.

- **Include cropped figures inline via Markdown (`![caption](/absolute/path/to/image.jpg)`) whenever the current surface supports inline image rendering** (copying the image into the conversation's artifact or media directory first if the host requires it).
- **In terminal-only CLI environments** where Markdown images do not render inline, save the cropped images (and, for multi-figure reports, a clean Markdown or HTML file) to disk and provide clickable file paths alongside the Paperpile PDF links.
- **On cloud/web surfaces with no shell**, use `get_page_images` with `output_format: "INLINE"` to inspect and analyze figures directly in context, and note that local image cropping requires a desktop/CLI environment.

---

## Choosing a sub-workflow

Match the user's request to one of six vetted sub-workflows:

| Sub-workflow                                      | Use when the user wants to...                                                                                                    |
| ------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| **1. Single-figure walkthrough and audit**        | Understand a specific figure in depth, trace its claims in the text, or check caption/data consistency                           |
| **2. Paper figure gallery**                       | Skim or display all figures from a paper, cropped without captions, as snapshots or a single horizontal strip                    |
| **3. Mega-figure sub-panel deconstruction**       | Split a multi-panel figure (`1a`–`1g`) into separate panel crops paired with each panel's caption slice and main-text quote-link |
| **4. Plot digitization**                          | Estimate numerical data points and error bars from a chart, scatter plot, survival curve, or heatmap                             |
| **5. Extract all figures to disk**                | Save cropped images of every figure in a paper (with or without captions) to a chosen local folder                               |
| **6. Representative figure digest across papers** | Pull the single most representative (or theme-matching) figure and headline quote from each paper in a folder, label, or list    |

---

## Workflow 1: Single-figure walkthrough and audit

1. **Locate the figure and its prose context.** Resolve the reference (`citekey` and `file_id`), extract the page carrying the figure caption with `get_text_content`, and run `search_library` (for example, `["[citekey] pdf:\"Fig. 2\"", "[citekey] pdf:\"Figure 2\""]`) followed by `get_text_content` around every hit so you have every main-text claim tied to the figure.
2. **Render and crop.** Fetch the figure's PDF page with `get_page_images` (`MEDIUM`, or `LARGE` for small labels). If the surface supports inline images and a shell is available, fetch via `DOWNLOAD`, crop the figure cleanly with `figure_tools.py crop`, verify the crop, and display it inline right below the Paperpile reference block.
3. **Walk through each panel.** Explain what is plotted, axes and units, visual encodings (colors, symbols, dashed baselines), controls, sample sizes (`n`), error-bar definitions, and statistical tests. Anchor every substantive claim with a verbatim quote and a Paperpile `#hl` quote-link (`[p. X](...)`).
4. **Audit internal consistency.** Cross-check the visual plot, the caption, and the main text: do category percentages sum to ~100%, do sample sizes match across panels and prose, and do visual differences match the strength of the written claim? Report any discrepancy plainly without speculation.

---

## Workflow 2: Paper figure gallery

Creates a visual overview of every figure in a paper, cropped to pure artwork without captions.

1. **Inventory all figures.** Use `get_text_content` across the paper's body pages to list every main figure (`Fig. 1` through `Fig. N`), its one-line caption title, and its physical PDF page number. Note if Extended Data or Supplementary figures exist, and stick to main figures unless asked otherwise.
2. **Download figure pages.** Call `get_page_images` once with the comma-separated figure pages, `output_format: "DOWNLOAD"`, and `size: "MEDIUM"`. Unpack with `figure_tools.py fetch-zip`.
3. **Crop out captions and page furniture.** Inspect the rendered pages (use `figure_tools.py grid` on pages with two-column layouts or wrapped text). Batch-crop pure figure artwork — excluding the `Fig. N | ...` caption paragraph, body text, and page headers/footers — using `figure_tools.py crop-batch` (with `"trim": true` if helpful). Visually inspect every crop.
4. **Build the horizontal gallery.** Stitch the verified crops into a single horizontal strip unless the user asked for separate per-figure images:
   ```bash
   python3 [skill_dir]/figure_tools.py gallery fig-01.jpg fig-02.jpg ... \
     --label "Figure 1" --label "Figure 2" ... \
     --out [out_dir]/[citekey]-figures-gallery.jpg
   ```
   `figure_tools.py gallery` normalizes figure heights while capping wide aspect ratios (`--max-item-width 1600`) so a short, full-width strip figure does not blow out the composite width. If a paper has more than 8 figures, consider `--max-per-row 4` or `5` so labels stay legible. Visually inspect the finished gallery.
5. **Present the result.** Show the Paperpile reference card, embed the gallery image inline if possible (or link the saved file), and follow it with a compact linked index (`**Figure 1** — [Caption title] [p. 2](...)`) so the user can open any figure in Paperpile in one click.

---

## Workflow 3: Mega-figure sub-panel deconstruction

Breaks apart a dense multi-panel figure (such as a 6–10 panel _Nature_ or _Cell_ figure) so each panel can be read alongside its own caption clause and main-text callout.

1. **Render at high resolution.** Fetch the figure's PDF page with `get_page_images(output_format="DOWNLOAD", size="LARGE")` (`4000` px) so individual sub-panels stay sharp after cropping.
2. **Segment the caption.** Read the full verbatim figure caption via `get_text_content` (including across a page turn if the caption spills onto the next page). Split it into:
   - the figure's overall title / shared legend notes, and
   - the exact verbatim clause describing each sub-panel (`a`, `b`, `c`, ...).
3. **Find the nearest main-text sentence for each sub-panel.** Run parallel `search_library` queries (`pdf:"Fig. 1a"`, `pdf:"Figure 1a"`, and combined forms like `pdf:"Fig. 1a,b"` or `pdf:"Fig. 1a–c"`), then widen each hit with `get_text_content` to capture the full verbatim sentence in the main text that introduces or interprets that sub-panel, along with its PDF page number.
4. **Grid and crop pure panel artwork.** Run `figure_tools.py grid` on the `LARGE` page image and inspect it to get exact `0..1000` panel bounds. Batch-crop **pure artwork only** for each sub-panel (`figure_tools.py crop-batch`), keeping each panel's letter (`a`, `b`), axes, internal legend, and scale bar inside its crop. **Do not bake or composite caption text into the cropped images.** Visually inspect every sub-panel crop to confirm adjacent panels were not clipped in or out.
5. **Present panel by panel.** Start with the Paperpile reference card and overall figure title (`[Figure 1, p. X](...)`). Then emit one section per sub-panel:
   - `### Panel a — [short descriptive label]`
   - The cropped sub-panel image inline, if possible on the current surface (otherwise a link to the saved sub-panel file).
   - **Caption:** verbatim caption slice for panel `a`, ending with a page link (`[Fig. 1 caption, p. X](...)`).
   - **In the text:** the verbatim main-text sentence referencing panel `a`, attributed with a Paperpile `#hl` quote-link (`"..." [p. Y](...#hl=...)`). If two panels share a single combined callout (`Fig. 1a,b`), state that clearly; if a panel is never cited directly in the body text, say so rather than forcing a weak match.

---

## Workflow 4: Plot digitization (estimating data points)

Extracts approximate numerical values from bar charts, line/scatter plots, survival curves, or heatmaps when raw values are only plotted graphically.

Read `[skill_dir]/references/plot-digitization.md` for the full calibration (`figure_tools.py grid --fine` + `calibrate`), scale/error-bar verification, and presentation rules before running this workflow.

---

## Workflow 5: Extract all figures to disk

Saves clean, high-resolution cropped figure files from a paper into a folder chosen by the user.

Read `[skill_dir]/references/extract-figures.md` for the option-confirmation, `LARGE`-resolution batch cropping, and stacked artwork+caption instructions before running this workflow.

---

## Workflow 6: Representative figure digest across a set of papers

Compiles a visual digest across a folder, label, or list of papers by selecting the single most representative figure (or the figure best matching a user-specified lens) and its most impactful main-text sentence from each paper.

Read `[skill_dir]/references/representative-figure-digest.md` for the full orchestrator steps, per-paper figure selection contract, and subagent prompt envelope before running this workflow.

---

## Reference: `figure_tools.py` CLI

For full command syntax (`fetch-zip`, `info`, `grid`, `crop`, `crop-batch`, `gallery`, `calibrate`), read `[skill_dir]/references/figure-tools.md`.

## Feedback

We welcome feedback on Paperpile's tools and skills. To report a bug, friction in a workflow, a feature request, or something that worked well, use the `send_paperpile_feedback` tool — or humans can email support@paperpile.com directly.
