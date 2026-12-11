# Workflow 6: Representative figure digest across a set of papers

Compiles a visual digest across a folder, label, or list of papers by selecting the single most representative figure (or the figure best matching a user-specified lens) and its most impactful main-text sentence from each paper.

## Who is reading this

This workflow has two roles:

- **The orchestrator** (the main conversation thread) runs Steps 1 and 3: resolves the paper set and optional visual lens, dispatches one subagent per paper in Step 2, then downloads the winning pages, crops the figures, and assembles the visual report.
- **A per-paper figure subagent** (dispatched in Step 2) analyzes **one paper only**, following the per-paper contract below and returning its selection to the orchestrator. It never downloads ZIPs for other papers, never crops final report images, and never publishes the final digest.

If your prompt did not explicitly name you a per-paper figure subagent, you are the orchestrator.

## Step 1: Resolve the papers in scope and the selection lens

- Resolve a Paperpile folder or label (`get_collections_from_library` -> `get_references_from_library`), a list of citekeys/titles (`search_library` with `search_full_text: false`), or a topic (`find-papers` skill first, saving chosen papers with confirmation).
- Check whether the user wants the **most representative figure overall** (central conceptual schematic, flagship benchmark, or headline empirical result) or a **focused lens** across all papers (for example, _"model architecture diagrams"_ or _"primary dose-response curves"_).
- 3–12 papers is the sweet spot. Above ~10 papers, warn the user upfront about token usage and concurrency waves and confirm before dispatching subagents. Scan titles for obvious off-topic outliers in a folder and flag them before running.

## Step 2: Analyze each paper in parallel (subagent contract)

When analyzing more than 2–3 papers and the harness supports subagents, dispatch one subagent per paper concurrently using the subagent envelope below (preferring the next-smaller or faster model tier where configurable). For 1–2 papers, the orchestrator may run this step directly.

When the current surface provides subagents, it does not fan out on its own — say how many agents to spawn, how the work splits between them, that you will wait for all of them, and what each should return. Keep concurrent subagents to about ten and let the rest follow behind. If the current surface has no subagent tool, run the per-item steps sequentially in the main conversation.

- Give each one the prompt below with the bracketed values filled in, and nothing else. It should not load other skills.

### Per-paper figure selection contract

For your assigned paper:

1. **Check PDF availability.** If `file_id` is missing, check `get_references_from_library`; if no PDF is attached, report `no PDF` and stop rather than guessing a figure from the abstract.
2. **Inventory main figures from full text.** Use `get_text_content` / `search_library` (`pdf:"Fig."`, `pdf:"Figure"`) to find all main figures, their physical PDF pages, their captions, and how centrally the Results and Discussion rely on each one. (If the PDF is scanned and has no extractable text, inspect pages with `get_page_images` at `SMALL` first.)
3. **Visually confirm the top candidate.** Pick the 1–2 strongest candidate figures for the stated lens and call `get_page_images` (`output_format: "INLINE"`, `size: "SMALL"` or `"MEDIUM"`) on those page(s) to confirm the winning figure is visually clear and self-contained (for example, preferring a clear schematic or key data figure over a text-only workflow box).
4. **Select the most impactful main-text sentence.** Read the main-text passages referencing the winning figure via `get_text_content` and pick the **single verbatim sentence** in the body text (not the caption) that best captures the paper's headline claim or takeaway from that figure. Verify its exact wording and physical PDF page number.
5. **Write notes and return.** Write the structured block below to `[scratch_dir]/[citekey]-figure-choice.md` and return **only** the file path plus that exact block in your final reply:

```markdown
# [citekey]

- **file_id**: [file_id, or "no PDF"]
- **Selected figure**: [e.g. Figure 2]
- **Figure PDF page**: [integer physical page in PDF]
- **Figure title**: [concise title from caption]
- **Why selected**: [1-2 sentences on what the figure shows and why it best represents the paper or lens]
- **Impactful quote**: "[exact verbatim sentence from main text referencing or interpreting this figure]"
- **Quote PDF page**: [integer physical page in PDF]
```

## Step 3: Crop winning figures and assemble the report (orchestrator)

Once all subagents return:

1. **Download only the winning pages.** For each paper with a selected figure, call `get_page_images(file_id=..., pages="[figure_page]", output_format="DOWNLOAD", size="MEDIUM")` (use `"LARGE"` if a figure has tiny text) and unpack into `[scratch_dir]/pages/[citekey]`.
2. **Crop and verify each figure.** Inspect each winning page, crop pure figure artwork without the caption (`[out_dir]/[citekey]-[fig].jpg`), and **visually inspect every cropped image** to verify clean bounds.
3. **Assemble the digest.** Order the papers purposefully (by theme, method family, or chronology rather than arbitrary citekey order). For each paper, present:
   - Its full **Paperpile reference block**.
   - **Representative figure (`[Figure N, p. X](...)`):** display the cropped figure inline if possible on the current surface (copying into the artifact directory first when required by the host, or linking the saved image path on terminal-only CLIs), followed by 1–2 sentences explaining what the figure shows.
   - **Key finding in the text:** the verbatim impactful sentence from Step 2, attributed with its Paperpile `#hl` quote-link (`"..." [p. Y](...#hl=...)`).
4. **Publish or save when appropriate.** For digests of 4+ papers, if the harness supports markdown artifacts with embedded local images, consider publishing the digest as an artifact (copying the cropped JPEGs into the artifact directory so they render inline) or offer to save the Markdown report alongside the cropped images in the user's workspace. Name any papers that could not be included (for example, no PDF attached).

---

## Subagent envelope (Workflow 6)

Give each per-paper subagent in Workflow 6 the prompt below with bracketed fields filled in, and nothing else.

<Begin: subagent envelope>
You are part of Paperpile's research skills.

## Execution context

You are running as a **per-paper figure subagent** inside a larger `analyze-paper-figures` run covering [N] papers. Your first action must be to load the `analyze-paper-figures` skill and read `[skill_dir]/references/representative-figure-digest.md`.

**Execute only the "Per-paper figure selection contract" under Workflow 6 (Step 2), and nothing else.** Do not crop images, do not build galleries, and do not write a multi-paper report — Step 3 belongs to the orchestrator.

Be straightforward, specific and concise. Your reader is a seasoned academic in the field.

## Selection lens

[Either "Most representative figure overall — select the single figure that best captures the paper's core contribution, mechanism, or headline result" OR the user's specific visual lens, verbatim.]

## Your paper

- **Citekey**: [citekey]
- **file_id**: [file_id]
- **Library ID**: [library_id, or "personal"]
- **Title**: [title]
- **Published**: [journal], [year]. DOI [doi]

## Scratch directory

`[scratch_dir]`
<End: subagent envelope>
