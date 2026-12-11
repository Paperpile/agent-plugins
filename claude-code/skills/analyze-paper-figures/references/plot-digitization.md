# Workflow 4: Plot digitization (estimating data points)

Extracts approximate numerical values from bar charts, line/scatter plots, survival curves, or heatmaps when raw values are only plotted graphically.

1. **Check the text and tables first.** Search the paper (`search_library` and `get_text_content`) before digitizing. Authors frequently state exact headline means, medians, $p$-values, or fold changes in Results or supplementary tables; report exact author-stated numbers (with `#hl` quote-links) whenever they exist, and use them to sanity-check your axis calibration.
2. **Render at `LARGE` and isolate the plot.** Fetch the page via `get_page_images(output_format="DOWNLOAD", size="LARGE")`, crop tightly around the target plot (preserving both axes, tick marks, tick labels, and legend), and overlay a fine coordinate grid:
   ```bash
   python3 [skill_dir]/figure_tools.py grid plot-crop.jpg --fine --out plot-grid.jpg
   ```
   Inspect `plot-grid.jpg` carefully.
3. **Verify scales, baselines, and error-bar definitions.** From the axis labels and verbatim figure caption, confirm:
   - whether each axis is **linear** or **logarithmic (`log10`)**, whether the axis has a break, and whether the baseline starts at `0` or a non-zero offset;
   - exact units and multipliers (for example, $\times 10^3$, `%`, $\log_2$ fold change);
   - what error bars or shaded ribbons denote (`SD`, `SEM`, `95% CI`, `IQR`) and the sample size `n`.
4. **Calibrate and interpolate with `figure_tools.py calibrate`.** Never perform pixel-to-value interpolation or log-scale math in your head. Record the `0..1000` grid positions of two widely separated tick marks per axis (`p1 -> v1`, `p2 -> v2`; note image `y` increases downward, so the bottom tick has a larger `p` than the top tick) plus each data marker's coordinates in a JSON spec, and run:
   ```bash
   python3 [skill_dir]/figure_tools.py calibrate calibrate-spec.json --csv [scratch_dir]/[citekey]-fig2b-estimates.csv
   ```
5. **Present the extracted values.**
   - **Table size rule:** Prefer an **inline Markdown table** whenever the extracted table has **20 rows or fewer and 10 columns or fewer**. If the table exceeds **20 rows or 10 columns**, write the full dataset to a CSV or Markdown file, present an artifact card if the harness supports artifacts (or link the saved file), and show only a compact preview in the conversation.
   - **Label estimates explicitly:** Mark every visually digitized value as a **visual estimate** (for example, `~42.5 ± 1.2%`), state the reading precision and the caption's error-bar definition, include the cropped plot inline if possible, and link to `[Fig. X, p. Y](...)`. If points overlap heavily or a heatmap colorbar lacks numeric ticks, state what cannot be resolved reliably.
