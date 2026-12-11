# Workflow 5: Extract all figures to disk

Saves clean, high-resolution cropped figure files from a paper into a folder chosen by the user.

1. **Confirm options before writing files.** Unless the user already specified both, ask for:
   - **Caption mode:** `figures with caption` or `figures without caption` (and confirm if they also want Extended Data / Supplementary figures; default to main figures).
   - **Target folder:** where on disk to save the exported images.
     Where the harness offers a structured question tool, use it; otherwise ask concisely and wait.
2. **Locate and download at `LARGE` resolution.** Map all target figures and their physical PDF pages via `get_text_content`, then fetch those pages with `get_page_images(output_format="DOWNLOAD", size="LARGE")` so exported crops are crisp (`4000` px page renders).
3. **Crop every figure cleanly.** Inspect each rendered page (using `figure_tools.py grid` where margins are tight) and export systematically named files (`[citekey]-fig-01.jpg`, `[citekey]-fig-02.jpg`, ...):
   - **Figures without caption:** crop pure figure artwork (`--trim --pad 12` if helpful), excluding captions, body text, and headers/footers.
   - **Figures with caption:**
     - When the caption sits directly below or above the artwork with no intervening body text, crop one bounding box enclosing both artwork and caption.
     - When the caption sits in an adjacent column or is separated from the artwork by unrelated body text, pass two `--box` flags to stack both original regions cleanly onto a white canvas with no stray prose between them:
       ```bash
       python3 [skill_dir]/figure_tools.py crop page-0004.jpg \
         --box <artwork_x0,y0,x1,y1> \
         --box <caption_x0,y0,x1,y1> \
         --pad 16 --gap 16 \
         --out [target_dir]/[citekey]-fig-02.jpg
       ```
4. **Verify and summarize.** Visually inspect every exported file to confirm nothing was clipped. Report the target folder, each saved filename with its pixel dimensions, and a brief linked figure list (`[Figure 1, p. 2](...)`). Show an inline preview or horizontal gallery if helpful and supported by the surface.
