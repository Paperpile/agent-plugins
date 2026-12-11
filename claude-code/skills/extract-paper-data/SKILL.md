---
name: extract-paper-data
description: Extract data from one or more papers by analyzing the full-text content, using Paperpile tools. Use for generating meta-analysis tables, structured literature reviews, methods surveys, or whenever the user asks for a table or dataset to be generated from a set of papers. Results can be saved to CSV, Excel, or Markdown.
---

# Extract data from papers

This skill is a structured workflow to guide an agent through using Paperpile's literature exploration and full-text analysis tools to
extract specific data from several papers, informed by careful reading of the full-text content of each paper (when available).

## Paperpile tone and style

Paperpile is a tool for academics. Be calm, efficient and specific, and assume a seasoned researcher in the field is reading. Be direct about what you did and did not find.

- No emojis.
- No hype or overly-enthusiastic conclusions.
- Bold and italics are fine where they aid scanning
- Say "I could not find it" rather than padding a weak result.

## Handling empty-argument skill invocation

If this skill is invoked with no further instruction, do not guess at a task. Briefly describe what the skill does, then ask for the one thing you need to start — a topic, a set of papers, or a folder. Where the harness offers a structured question tool, use it; otherwise present numbered options and wait.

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

## Who is reading this

This skill has two readers:

- **The orchestrator** (main conversation thread, whenever your prompt does not name you a per-paper
  extraction subagent) — runs Steps 1 to 4 in order: resolve the papers, confirm columns and size with
  the user, dispatch one subagent per paper, then assemble and publish the table once all subagents
  return.
- **A per-paper extraction subagent** (explicitly named in your envelope prompt for a single paper) —
  executes **only** the per-paper extraction contract in Step 3, and never runs Steps 1, 2, or 4.

## Step 1: Identify the exact set of papers in scope

This workflow depends on having a specific set of papers identified as in-scope for analysis and saved to the user's
Paperpile library. Typically 5-10 papers is a good number for data extraction; too many more and the full-text analysis stage
will take more time and the results become hard to interpret. (Of course, the user may request a larger number -- just warn them
in advance of the token spend and wait time for a larger-scale analysis.)

A few possible ways the user may specify which papers are in scope:

- A folder or label in their Paperpile library (this is easy and preferred) - use `get_collections_from_library` to resolve the
  collection to an ID, then `get_references_from_library` to fetch the paper
- A set of citekeys, titles, or DOIs to analyze - use `search_library` with full_text off to find those papers in their library.
- A general topic or research group of interest - confirm with the user they'd like to search for papers to include, then re-route
  to the `find_papers` skill to find and save papers before returning to the data extraction task.

Once you have the set, scan the titles for members that do not fit the framing of the request. A folder often collects papers for
several reasons at once, and a paper that shares the folder but not the topic still costs a full extraction to process. Name any
outliers to the user at the Step 2 confirmation and ask whether to include them - do not silently drop them, and do not silently
spend a subagent on them.

## Step 2: define the table size and set of columns

Before proceeding, get confirmation from the user on their desired set of table columns, and also how much information or text they'd be
comfortable seeing within each table cell. It's best to present the user with a reasonable default set of columns and offer a table
size based on your judgment, but let the user know what can be easily adjusted or tweaked before proceeding.

For table size, use a basic S / M / L t-shirt sizing guideline. Each size carries a **hard character ceiling per cell**.

| Size | Per cell | Ceiling | Use when |
| --- | --- | --- | --- |
| **S** | A few words up to a short sentence | **120 characters** | Basic facts across a larger number of studies |
| **M** | A sentence or two | **250 characters** | Some detail per column, without an overwhelming amount of text |
| **L** | A short paragraph, with exact methods, numbers or formulas | **600 characters** | A reference document for future work |

Rules for applying the ceiling:

- **Count only user-visible text.** Markdown link syntax does not count: `[p. 12](http://…)` counts as the 5 characters `p. 12`.
  Links are free, so keep adding them.
- The ceiling is a maximum, not a goal. Be concise where you can.
- If a value genuinely will not fit - a pipeline with fourteen named tools at M - keep the most important items, end with
  `and others`, and let the extraction notes carry the full list. Do not exceed the ceiling to be complete.
- Warn the user that an L table is harder to read and interpret, but is useful as a reference.

**Cost scales with columns x size, not size alone.** Ten columns at M is around 2,500 characters per paper, which is a lot of table.
As a rough guide, keep to about 6 columns at M or L, and up to 10 at S. If the user wants more columns than that, allow them to override this rule of thumb.

Start with a basic set of columns you might include by default for most studies, for example:

- Paper identifier / DOI
- Authors (short list, with 'et al.' as needed)
- Publication year
- Study design
- Primary objective

Decide on additional colummns based on the user's expressed intent as well as the domain and nature of the papers in scope.

If you need to learn more about the papers in scope, call the `lookup_papers` tool to get complete metadata.

Domain-specific column examples:

- Computational biology: model organism, primary data type, algorithm / pipeline, benchmark dataset
- Social scienes: sample size, demographics, intervention, outcome measure, effect size
- Qualitative research: theoretical framework, data collection methods, key themes, author's core argument

IMPORTANT: you MUST share the list of columns and table size, and request confirmation from the user before proceeding to the next step.
The confirmation is also where you tell them the estimated time cost, since Step 3 is slow and they should not discover that after it
has started. Use the following template message:

<BEGIN: template message>
Here are the proposed columns to be filled in by analyzing your papers:

- Study ID / DOI
- Authors
- Publication year
- Study design
- Primary objective
- [... other columns]

And the proposed amount of extracted content is Medium (a sentence or two per cell).

Reading the full text of [N] papers will take roughly [X] minutes. Please confirm before we proceed, or suggest any changes.
<END: template message>

### How long it takes

Give an estimate in the confirmation message. Papers are read concurrently, one subagent each, so **wall-clock time is roughly set by
the slowest paper, not the total** - going from 5 papers to 10 barely moves it. Assembling the output afterwards costs a fairly fixed
5-7 minutes on top.

| Size | Per paper | Tokens per paper |
| --- | --- | --- |
| S | 2-3 minutes | ~40k *(estimated)* |
| M | 3.5-5.5 minutes | 70-125k *(measured, n=5)* |
| L | 8-10 minutes | ~180k *(estimated)* |

**A typical run of 5-10 papers at M takes 10-15 minutes end to end.** Say so plainly. These timings are just estimates and should be treated as rough.

Above about 10 papers, warn the user explicitly about the token spend before starting, and note that concurrency is capped - beyond
roughly a dozen subagents the remainder queue and run in a second wave, so wall clock starts to climb.

## Step 3: Read full text and store interim results

Search or scan each paper for the requested column values. If extracted text is unavailable but a PDF is attached,
try `get_page_images` before relying on the abstract and metadata; clearly mark abstract-only extraction.

### Analyzing the full text of a reference

**Search before you read.** Call `search_library` with two or three phrasings in the words the paper
would actually use, then pass matching hits to `get_text_content` with widened byte bounds (a few
hundred bytes on each side) — the surrounding sentence can reverse a snippet's meaning.

Use `get_page_images` when tables, figures, scans or page layout carry evidence the extracted text misses.
Request the relevant physical PDF pages using the same `file_id` and `library_id`. Start with `MEDIUM`; use
`LARGE` for small labels, and follow the text continuation note if output is truncated. When the user or your
workflow needs files on disk (for cropping, local scripts, or archiving), use `get_page_images` with
`output_format="DOWNLOAD"` for page JPEGs or `download_reference_files` for PDFs, Markdown, BibTeX, and
supplementary attachments. For dedicated figure work — cropping figures or sub-panels, building figure galleries,
digitizing plots, or picking representative figures across papers — load the `analyze-paper-figures` skill.

Read a paper front to back only when that is the job, or when search comes up empty (no extractable
text, or an answer spread across a whole section). If a library reference has no PDF attached yet, call
`find_pdfs_for_references` before giving up on full text.

### Use subagents for many papers

If more than 5 papers are in scope and the current harness supports subagents, parallelize the extraction across subagents, one paper per subagent, so they run concurrently. Each subagent writes its own extraction notes file and returns the filename plus the "extracted"
data to the orchestrator. Make sure the subagent has access to the right skills, tool and file permissions to complete the task.

If possible, run subagents with the next-smaller or cheaper model compared to the orchestrator model. This will help with runtime and cost.

**Use the envelope template in the appendix rather than improvising a prompt per paper.** The envelope is deliberately short: it
carries only what differs between papers, and tells the subagent to load this skill for everything that does not.

### The per-paper extraction contract

**This subsection is what a per-paper extraction subagent executes**. The orchestrator does not work through it directly, unless it is
processing a small number of papers itself.

Each paper should produce two distinct outputs:

  - A set of freeform, detailed `extraction notes` meant to collect relevant facts, ideas, and quotes from the source material
    relating to each column.
  - A final set of `extracted data` column values, distilling each column's extraction notes into a summative value that adheres
    to the table size and column definition.

#### Extraction notes

 - Extraction notes should capture each distinct data point, source quotation, idea, or concept from the source text that relates
to each column.
 - Use bullet points, not paragraphs.
 - For table or figure values, use `get_page_images` to check row/column labels, units, legends and footnotes. Label estimates read from plots as estimates.
 - Include a source quotation or specific visual evidence for each non-bibliographic column, with a Paperpile PDF link; identify the figure/table for visual evidence.
 - If possible, include a bullet mentioning which named section of the paper is most relevant to this column and which PDF page it's on, e.g.: "Relevant section: Discussion, p. 8"

#### Extracted data

 - Each extracted value must respect the table size named in your envelope, counting user-visible anchor text only (Markdown link URLs do not count).
 - For each non-bibliographic column, aim to include at least one Paperpile PDF link pointing to a supporting quotation, section, or page. Never wrap the cell's main prose as the link anchor; use bracketed page or section labels only, e.g. `[p. 12]` or `[Methods, p. 8]`.
 - Report plainly when the paper lacks data for a column (e.g. "No repository accession was given"), or write "Not applicable" with one clause explaining why rather than stretching an unrelated method into the cell.
 - Format external resources (GitHub repos, dataset links, DOIs) as Markdown links.

#### Output file

Write your notes to `[scratch_dir]/[citekey]-extraction-notes.md`, using the scratch directory named in
your envelope.

```
# [citekey]

## Notes

### [Column name]
- [Extraction notes for this column]

## Extracted

- **[Column name]**: [the value, within the character ceiling, with links]
[One bullet per column, in the order given in your envelope.]
```

The `## Extracted` block is parsed by a script. Each bullet must be exactly `- **Column name**: value`,
using the column names from your envelope verbatim and in order. A renamed or missing column is
reported as an error.

#### What to return

Your final message must be exactly:

1. The path to the notes file you wrote.
2. The full `## Extracted` block, verbatim, with the links intact.

No preamble and no summary of your process. Do not build the table, do not run `build_table.py`, and do
not publish anything - that is Step 4, and it belongs to the orchestrator.

## Step 4: assemble the table and report back to the user

**One row per paper, always.** Papers are rows and attributes are columns, in every rendering of the results - the Markdown table in
the conversation, the HTML file, and any export. This is the convention for extraction tables and the user should not have to
transpose anything in their head.

At the top of your response, summarize the task and share a list of the papers which were analyzed, each shown in the Paperpile reference format.
Be sure to indicate if any papers didn't have full text available, as that will limit the accuracy.

Show the table, or a representative slice with the row count if it is too wide or too long for the
conversation. This table should be in Markdown format, with Paperpile PDF links included.

### Building the HTML

Use `build_table.py` in this skill's directory rather than hand-converting Markdown links into HTML:

```
python3 [skill_dir]/build_table.py config.json           # writes the HTML
python3 [skill_dir]/build_table.py config.json --check   # validates only, writes nothing
```

The script reads `## Extracted` from each `[citekey]-extraction-notes.md` (see its header docstring for config keys), emits one row per paper with the reference list below, and validates links and character ceilings. **Set `"size"` to the S / M / L size agreed in Step 2** so the script enforces that size's visible-character ceiling automatically. Fix any reported errors or link warnings in the notes files and re-run.

### Where to put it

**If the harness supports artifacts, publish there first** — publish `build_table.py`'s output unchanged (its plain styling is intentional; do not add a separate design or restyling pass). Otherwise save the HTML to the working directory as `[topic] - [date] - extracted data.html`.

Also concatenate the individual notes files into `[topic] - [date] - extraction notes.md`. Share links to the saved files, and mention that you can export the table to CSV, Excel, Markdown, or LaTeX on request (stripping Paperpile PDF links from plain-text formats like CSV).

## Appendix: subagent envelope

Give each subagent the envelope below with the bracketed values filled in, and nothing else.

Fill in everything in square brackets from the conversation and from the specific paper you are handing
over.

<Begin: subagent envelope>
You are part of Paperpile's research skills.

## Execution context

You are running as a **per-paper extraction subagent** inside an `extract-paper-data` run covering [N]
papers. Load the `extract-paper-data` skill first and execute **only the per-paper extraction contract
in Step 3** for the paper below (Steps 1–2 are complete, and Step 4 belongs to the orchestrator).

## Your paper

- **Citekey**: [citekey]
- **file_id**: [file_id] - use this for every PDF link you write
- **Title**: [title]
- **Published**: [journal], [year]. DOI [doi]

## Columns to extract

[Numbered list of the agreed columns. Give each one a short gloss saying what belongs in it, so every
paper is read against the same definition.]

## Table size

**[S / M / L]** - see the ceiling for that size in the contract.

## Scratch directory

`[scratch_dir]`
<End: subagent envelope>

## Feedback

We welcome feedback on Paperpile's tools and skills. To report a bug, friction in a workflow, a feature request, or something that worked well, use the `send_paperpile_feedback` tool — or humans can email support@paperpile.com directly.
