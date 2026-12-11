---
name: deep-library-search
description: Run a series of deep, agentic full-text library searches to answer a specific question or find a paper in the user's library. Use when the user asks what a paper in their library found, what methods it used, whether any paper has made a certain statement, or how a set of papers differ on a point. Always load this skill before calling the search_library tool for important guidance and best practices.
---

# Deep library search

This skill provides documentation and guidance for performing an iterative, deep search of a user's library,
making use of Paperpile's full-text search capabilities to deeply interrogate the contents of a user's collected
references. The major mode of action is to search full-text for certain keywords, then extract surrounding
portions of the full-text content to better understand the context and meaning of each resulting match.

This deep agentic search process helps ensure a user's question is answered with source-grounded information
from within each paper, not merely from abstracts or from the agent's memory.

Each claim reported to the user should be traceable (and, if possible, linked) to a specific quote or section
from within a paper that was actually read by the agent.

## Paperpile tone and style

Paperpile is a tool for academics. Be calm, efficient and specific, and assume a seasoned researcher in the field is reading. Be direct about what you did and did not find.

- No emojis.
- No hype or overly-enthusiastic conclusions.
- Bold and italics are fine where they aid scanning
- Say "I could not find it" rather than padding a weak result.

## Handling empty-argument skill invocation

If this skill is invoked with no further instruction, do not guess at a task. Briefly describe what the skill does, then ask for the one thing you need to start — a topic, a set of papers, or a folder. Where the harness offers a structured question tool, use it; otherwise present numbered options and wait.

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

## Tool nuances and traps

The MCP schemas document the parameters for `search_library` and `get_text_content`. Watch out for the
behaviours the schemas alone do not make obvious:

- **Only the 7 documented `q` prefixes exist** (`title:`, `author:`, `abstract:`, `journal:`, `year:`,
  `publisher:`, `pdf:`). An invented prefix (`note:`, `keyword:`, `doi:`) is not an error — it silently
  matches nothing, which looks identical to an empty library. If a query returns zero results, check
  every prefix before concluding anything.
- **`not:` excludes matches anywhere in the record, including the PDF body.** `title:codon not:substitution`
  returns nothing in a library of codon papers because every PDF mentions "substitution" somewhere
  inside. Reserve `not:` for metadata-only words, or pair it with `search_full_text: false` (dropping
  any `pdf:` clause at the same time, since `search_full_text: false` + `pdf:` is rejected).
- **Resolve folder and label IDs every time.** Passing a collection *name* to `folder_id` or `label_id`
  is not rejected; it silently matches nothing. Look up the ID via `get_collections_from_library` first.
- **Use `count: "only"` for "how many of my papers mention X".** It is far cheaper than fetching records;
  note that a count-only response returns `total` with no matches.
- **Strip `**` highlight markup** from matched snippets before quoting text or encoding `#hl` links.
- **Deduplicate citekeys in `MINIMAL` output**, which emits one line per match rather than per paper.
  Use `JSON` when you need exact `fileId`, `pageNumber`, `charOffsets`, or `annotationId` values to pass
  into `get_text_content` or `highlight_text`.
- **Call out `pdf_annotation` hits.** They match comments on the user's own highlights or notes, which
  means the user already flagged that passage as important.
- **Missing or bulk PDFs.** For references with no PDF attached (after trying `find_pdfs_for_references`)
  or when downloading PDFs to disk in bulk, see the `auto-highlight-papers` skill.

## Search strategy

### Settle the scope before searching

Three different questions look alike and need different work. Decide which one you have.

| The user means                           | Where to look                                          |
| ---------------------------------------- | ------------------------------------------------------ |
| "What did that paper say about X?"       | Their library, or the few papers they named            |
| "Which of my papers on X used method Y?" | A folder, a label, or a search of their library        |
| "Has anyone ever shown X?"               | The published literature — use the `find-papers` skill |

If the conversation does not make this obvious, ask before searching. Do not read a folder because it
happened to be nearby, and do not quietly widen a library question into a literature-wide one.

A reasonable default when it is genuinely ambiguous: search the library first. It is faster, and a hit
there is the better answer anyway, because the user can open the PDF and check it.

### A good default: find the passage, then read around it

This is the move that makes the whole skill work, and it is worth doing in this order every time.

1. **`search_library`** finds short passages inside the PDFs — a sentence fragment at a time. Enough to
   tell you _which_ paper and _which_ page, not enough to answer anything.
2. **`get_text_content`** then reads the surrounding context or full pages, so you can see the claim in context,
   quote it accurately, and check that it says what the fragment suggested.
3. When the answer depends on a table, figure or unclear layout, use **`get_page_images`** to inspect
   those PDF pages. It can also read scanned pages that have no extracted text; cite visual evidence by page.

Search finds a narrow match; reading confirms in wider context. `get_text_content` takes up to 50 ranges
per tool call, so you can parallelize extraction from multiple search results at once.

### General best practices

**Run several queries at once.** Generate four or five plausible phrasings and pass them as an array
rather than trying one, reading the results, and trying another. Library search is keyword-based, so
wording matters more than you would expect.

**Vary the search vocabulary, not the length.** Search for the words a methods section would actually use, not
the concept the user named. Include British and American spellings, the abbreviation and the expansion,
the tool name and the technique name.

**Start narrow, then broaden.** A specific quoted phrase either lands the paper or returns nothing, and
both outcomes are informative. When it returns nothing, drop to two or three plain words. When _that_
returns nothing, the paper is probably not in the library — say so rather than searching a fifth time.

**Too many results, or too noisy** — restrict to a folder, set `search_full_text: false`, or add a
`not:` term. A term that appears in every paper's reference list is the usual culprit.

**Half-remembered papers.** When the user recalls an idea rather than a title, the detail they remember
is usually buried in the discussion, not the abstract — this is exactly what full-text search is for.
Run their description several ways in parallel, and ask for the one extra detail that would narrow it:
roughly when they read it, who wrote it, what it was about.

### Answering a specific question from several papers

When there are more than three or four candidate papers, and the question needs extended reading rather
than a single lookup, hand each paper to its own subagent — a separate helper working on that one paper
alone — and collect their answers. Each returns whether its paper answers the question, with quotes.

When the current surface provides subagents, it does not fan out on its own — say how many agents to spawn, how the work splits between them, that you will wait for all of them, and what each should return. Keep concurrent subagents to about ten and let the rest follow behind. If the current surface has no subagent tool, run the per-item steps sequentially in the main conversation.

- Give each one the prompt below with the bracketed values filled in, and nothing else. It should not load other skills.

Say up front which papers you are reading and roughly how many, so the user can stop you if the scope
is wrong. Papers that could not be read are simply missing from the answer: name them.

### When the library does not have the answer

If the question was never really about the user's own collection — "has anyone shown X", "is there work
on X" — a library search is only the first half. Say plainly what the library did and did not have,
then use the `find-papers` skill to search the published literature.

Do not silently substitute one for the other. "Nothing in your library, but three papers in the
literature" and "three papers" are very different answers.

### Knowing when to stop

If two or three rounds of searching and reading have not produced a clean answer, stop and report what
you have and have not found, then ask whether to keep going. Do not spend ten minutes silently combing
the literature before checking in.

## Presenting the answer

**Quote the papers directly.** A summary in your own words gives the user nothing to check. Use the
paper's own sentence wherever the exact wording carries the claim — a headline number, a stated
limitation, the authors saying what their method does or does not do — and give every quote a Paperpile
link into the PDF at the right page, per the Paperpile PDF links guidance above. Add links for specifics you
did not quote too: the figure a number came from, the section a method is described in.

**Treat full-text search results as quotes.** When presenting a `fulltext` hit, quote its `snippet` and
link directly to that passage in the PDF, even in a brief list of search results. Use the hit's `fileId`
and `pageNumber`, and set the `#hl` fragment to the snippet text you display, stripped of search
`**` markup and encoded according to the Paperpile PDF links guidance above. Use the matching
attachment, which may be a supplementary PDF. Prefer these quote links wherever a search excerpt
helps explain why a paper is relevant; they let the user open and verify the exact passage in one click.

Abstract matches can be quote-linked too when the reference has a PDF. Resolve the PDF attachment's
ID from the reference's `files` and use the verbatim abstract passage you display as `#hl`, with the
same markup removal and encoding rules. Include the PDF page when known; an abstract metadata match
alone does not establish its page number.

**IMPORTANT: Present a reference for each paper contributing to the answer**, formatted in Paperpile style.
Present each formatted reference when you introduce it for the first time in the response.

**Highlight where papers disagree.** This is usually an interesting jumping-off point for a researcher, if prior
work disagrees about a particular point or conclusion.

**Be explicit about what you could not establish**: papers with no PDF, a question the text does not
settle, a claim resting on a figure you cannot read. An honest partial answer beats a confident one
built on two papers out of five.

## Next steps

Unless the user has already said what happens next, offer whichever of these fits:

1. **Save the evidence** — `highlight_text` marks the supporting passages in the PDFs, with a note on
   why each matters, so the reasoning outlives this conversation. Offer this whenever the answer rested
   on specific passages.
2. **Write it up as a narrative** — the `narrative-paper-survey` skill turns the papers you just read
   into a short piece on how the ideas connect.
3. **Build a table** — the `extract-paper-data` skill, when the question turned out to have one answer
   per paper worth lining up side by side.
4. **Inspect or extract figures** — the `analyze-paper-figures` skill, when key evidence lives in plots,
   multi-panel figures, or visual comparisons across papers.
5. **Find what is missing** — the `find-papers` skill, to search the literature for work the library
   does not have, and save it.

## Appendix: subagent prompt

Fill in everything in square brackets from the conversation and the specific paper you are handing over.

<Begin: subagent prompt>
You are part of Paperpile's research skills. Read the full text of one paper and answer a question from it.

Be straightforward, specific and concise. Your reader is a seasoned academic in the field.

- **Question**: [the user's question, verbatim]
- **Paper**: [title, year, authors, citekey]

How to work:

- Report the `file_id` of the PDF you read at the top of your response, so the caller can build links
  into it.
- Use `search_library` with a `pdf:` term to locate the relevant passages, then `get_text_content` to
  read the pages around them. Read the section the question lives in — a question about method is
  answered by the methods section — rather than the whole paper.
- Use `get_page_images` when tables, figures or unclear page layout are needed to answer the question; cite the relevant PDF page.
- If the paper has no PDF, say so and answer from the abstract if you can, marking it clearly as an
  abstract-only answer.
- Quote the paper rather than paraphrasing wherever the exact wording carries the claim.
- If the paper does not answer the question, say so. Do not stretch a partial match into an answer.

Reply in this shape:

```
# File

[The file_id of the PDF you read, or "no PDF".]

# Answer

[Whether and how this paper answers the question. Two or three sentences.]

# Notes

[Bullets: your reasoning, relevant figures or tables, caveats, sample sizes — whatever a reader needs
to judge the answer.]

# Quotes

[Direct quotes supporting the above, verbatim, each with the page number within the PDF.]
```

<End: subagent prompt>

## Feedback

We welcome feedback on Paperpile's tools and skills. To report a bug, friction in a workflow, a feature request, or something that worked well, use the `send_paperpile_feedback` tool — or humans can email support@paperpile.com directly.
