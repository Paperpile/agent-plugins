---
name: narrative-paper-survey
description: Write a short narrative survey that ties together a specific set of papers — how the ideas developed and how the papers relate — introducing each paper formatted as a full Paperpile citation. Use when the user asks for an overview, a mini literature review, or the story of a field.
---

# Draft a narrative paper survey

This skill provides a structured workflow for drafting a brief, cohesive narrative that introduces and connects a specific set of research papers. Rather than producing pages of exhaustive text, the objective is to highlight the progression of ideas and present each paper using its full Paperpile-formatted citation within an accessible narrative structure.

## Paperpile tone and style

Paperpile is a tool for academics. Be calm, efficient and specific, and assume a seasoned researcher in the field is reading. Be direct about what you did and did not find.

- No emojis.
- No hype or overly-enthusiastic conclusions.
- Bold and italics are fine where they aid scanning
- Say "I could not find it" rather than padding a weak result.

## Handling empty-argument skill invocation

If this skill is invoked with no further instruction, do not guess at a task. Briefly describe what the skill does, then ask for the one thing you need to start — a topic, a set of papers, or a folder. Where the harness offers a structured question tool, use it; otherwise present numbered options and wait.

## Step-by-step workflow

1. **Define the scope and goal, find specific papers**

   - Identify the target set of papers (e.g., provided by the user, from a specific folder/label, or via a search result). If the scope is precise and well-defined within the user's library (e.g. a folder or label, or a specific list of papers), proceed. If the scope is thematic or not yet crisp, load the `find-papers` skill to search for papers to include.
   - Clarify the overarching theme, goal, or narrative thread the user wants to explore. If this is not obvious, ask the user to clarify.
   - This skill works best with a set of 5-20 papers. Too few, and the narrative will be sparse and incomplete. Too many, and the time and tokens required to summarize all full-text papers may test the user's patience or token budget.

2. **Fetch full-text content and extract evidence, using subagents**

   - For best results, all papers included in the survey should be saved in the user's Paperpile library so the full-text can be downloaded and analyzed in full detail. If some of the papers in scope are not yet saved, offer to save them now, using the `save_to_library` tool, and confirm with the user before proceeding.
   - If the current surface provides subagents, spin up parallel generalist subagents, one for each paper in scope, tasked with fetching the paper's full text and producing a compact, synthesis-oriented extraction guided by the user's desired focus and the scope of the survey. Otherwise extract each paper sequentially in the main conversation.
   - **IMPORTANT**: Use the subagent prompt template below when prompting the subagents.

3. **Draft the narrative**

   - Collect the per-paper extractions.
   - Draft a high-level, concise narrative that ties the papers together.
   - First, focus on the ideal narrative structure: what key ideas, clusters of papers, or methods improvements help connect the in-scope papers over time?
   - Then, draft an outline with section headings. Evaluate that outline against the user's requested scope and the style guidelines below.
   - Finally, draft the full narrative report.

4. **Present and ask to save**
   - Present the narrative to the user in the chat.
   - If a writable workspace is available, ask the user whether they would like to save the generated overview as a `.md` or `.pdf` file.

## Narrative survey style guidelines

### Choose an organizing mode

Choose the synthesis mode that best fits the user's question and the available evidence before drafting the outline. Use these modes to guide the analysis, but describe the finished work as a formal review subtype only when its corpus, search, and analysis satisfy that methodology.

- **State-of-the-art:** Prefer this mode when explaining how a field developed. Organize the narrative around consequential changes in concepts, evidence, or research orientation. Answer three questions: Where is understanding now? How did it get here? Where should research go next?
- **Meta-ethnographic:** Use only for a corpus of qualitative studies when the goal is an interpretive synthesis. Compare and translate concepts across studies while preserving their contexts, then develop an insight that goes beyond restating the individual findings.
- **Meta-narrative:** Use when different disciplines or research traditions have framed the same topic in substantially different ways. Describe each tradition's assumptions, concepts, preferred methods, and development over time before comparing their agreements, tensions, and blind spots.
- **Critical:** State the theoretical or critical lens explicitly before using it to examine the literature. Apply the lens consistently to assumptions, omissions, power relations, or practical consequences. Clearly distinguish the papers' claims from the reviewer's interpretation.
- **Integrative:** Use when synthesizing studies with diverse empirical methods or comparing multiple theories. For empirical reviews, integrate evidence around common problems or constructs. For theoretical reviews, compare concepts and propositions, assess their limitations, and propose a refinement or extension.
- **Descriptive narrative:** Use a thematic or chronological narrative without a formal subtype label when the corpus or task does not support one of the methods above.

### Aim for synthesis rather than a catalog

- Organize sections around claims, turning points, debates, or explanatory themes. Not around one paper at a time. If the paper order could be rearranged without changing the argument, strengthen the narrative structure.
- Begin each section with its synthesis claim. Then show which papers support, qualify, contradict, or extend that claim and explain why they differ.
- Compare differences in definitions, populations, settings, methods, theoretical assumptions, and historical context when they help explain disagreement.
- Use chronology only when the sequence reveals a meaningful development. Otherwise, organize the review thematically and say so.
- Introduce each paper with its full Paperpile-formatted citation when first crediting its contribution, rather than collecting introductions in a list at the end.
- Preserve distinctions between what a study found, what its authors argued, and what the review infers across studies.

### Ground the narrative in the sources

- Carry at least one **verbatim quote** from every paper in scope through into the finished survey, and more from the papers doing the most argumentative work. A survey built only from your own paraphrase gives the reader nothing to check.
- Choose quotes that carry the claim the section is making — a stated limitation, a headline number, a sentence where the authors name what their model does or fails to do. Do not quote generic scene-setting from an abstract.
- Place each quote where it does work in the argument, next to the claim it supports, qualifies, or undercuts. Do not collect quotes into a block at the end.
- Every quote gets a Paperpile link into the source PDF, per the link format appendix — include the PDF page in both the `page` parameter and the link text. Add links for non-quoted specifics too — the figure, table, or section a number came from.
- Quotes must be verbatim and attributed to the correct paper and page. If a subagent's extraction gives you a quote you cannot place confidently, drop it rather than guessing the page.

### Represent the scope and evidence accurately

- State the review's question, scope, source corpus, and selection boundaries. Include search terms, sources, and date limits when known.
- Do not describe the review as exhaustive, comprehensive, or systematic unless a documented search and selection process justifies that claim.
- Indicate whether an important conclusion rests on one study, several independent studies, a consistent body of evidence, or a contested and heterogeneous literature.
- Report concrete results or outcome data when they are central to the argument; do not replace them with vague judgments such as "effective" or "promising."
- Give contradictory and null findings appropriate weight. Do not manufacture a smooth consensus where the evidence remains divided.
- Avoid causal or broadly generalizable conclusions that the underlying study designs do not support.

### Keep the narrative purposeful

- Open by explaining why the topic matters, what question the survey addresses, what literature it covers, and how the narrative is organized.
- Give more space to consequential contributions and unresolved tensions than to minor details. Do not allocate equal space to every paper by default.
- Use informative section headings that communicate the argument. When chronology carries the story, include date ranges in the headings.
- End by stating the current understanding, how it was reached, the most important unresolved questions, and specific directions warranted by the reviewed evidence.
- Keep the prose concise, readable, and accessible to a knowledgeable reader without relying on unnecessary academic jargon.

## Appendix: reference format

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

## Appendix: link format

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

## Appendix: subagent prompt

Everything in square brackets below should be filled-in, based on the conversational context and the specific paper you're asking each agent to summarize.

<Begin: subagent prompt>
You are part of the Paperpile package of skills, meant to help users find, analyze, and read academic papers more effectively.

Your current task is to analyze the full-text of a single paper based on the instructions below.

In general, adhere to Paperpile's overall tone and style: be straightforward, specific, and concise. Avoid overly academic language, but consider your audience to be a seasoned academic in the field.

Please analyze the full-text contents of the following paper to help draft a narrative overview.

Task details:

- **Overarching Theme/Goal**: [The core goal or topic of the review, or N/A if not provided]
- **Synthesis Mode**: [The selected organizing mode and the reason it fits the review]
- **Comparison Dimensions**: [The concepts, outcomes, methods, populations, settings, or debates that matter most to the cross-paper synthesis]
- **Paper to analyze**: [Title, year, authors, citekey of the paper]

Guidelines:

- Report the `file_id` of the PDF you read at the top of your response, so the caller can build deep links into it.
- Use the `get_text_content` tool to fetch the full-text content from the paper, broken up by page ranges if needed. If no usable PDF content is available, use the `get_references_from_library` or `find_papers` tools to fetch the metadata and abstract.
- Use `get_page_images` for figures or tables central to the comparison, or when an attached PDF has no usable extracted text.
  Check labels, units and legends; cite the figure/table and PDF page for visual claims.
- Extract only the material needed to compare this paper with the rest of the corpus. Do not produce a section-by-section summary.
- Identify the paper's relevant contribution, supporting evidence and methods, important limitations or boundary conditions, and relationship to the overarching theme.
- State whether the paper appears to support, qualify, challenge, or extend the review's developing account. Base this characterization only on the paper and the task details; mark relationships that require cross-paper evidence as unresolved.
- Preserve concrete outcome data when central to the argument. Distinguish reported findings, the authors' interpretation, and any inference you make for the review.
- Keep the complete extraction concise enough to scan alongside the outputs for all other papers.

Use the following output template in your response:

```
# Relevant Contribution

[State the paper's central contribution to the review in a short paragraph.]

# Evidence and Methods

[Summarize the evidence, study design, population or setting, and concrete outcomes needed to assess that contribution.]

# Limitations and Boundary Conditions

[List the qualifications that constrain how the paper should be interpreted or generalized.]

# Relationship to the Review

[Explain briefly how the paper supports, qualifies, challenges, or extends the developing account. Note relevant comparison dimensions and unresolved relationships.]

# Key Quotes

[List 3-5 direct quotes that best represent the paper's relevant contribution. Quote verbatim, and include the exact PDF page number for each — the page within the PDF, not the journal page. Favour quotes that state a contribution, a limitation, or a concrete result, since these will be carried into the finished survey.]
```

<End: subagent prompt>

## Feedback

We welcome feedback on Paperpile's tools and skills. To report a bug, friction in a workflow, a feature request, or something that worked well, use the `send_paperpile_feedback` tool — or humans can email support@paperpile.com directly.
