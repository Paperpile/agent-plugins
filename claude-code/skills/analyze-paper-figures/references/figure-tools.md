# `figure_tools.py` quick reference

`figure_tools.py` lives in this skill's directory (`[skill_dir]/figure_tools.py`). Default coordinates are `0..1000` (`norm1000`) from top-left `(0, 0)` to bottom-right `(1000, 1000)`.

```bash
# 1. Download and unpack a get_page_images(output_format="DOWNLOAD") ZIP
python3 [skill_dir]/figure_tools.py fetch-zip "<signed_https_url>" --out-dir [scratch_dir]/pages

# 2. Check image pixel dimensions
python3 [skill_dir]/figure_tools.py info [scratch_dir]/pages/*.jpg

# 3. Overlay a 0..1000 coordinate ruler grid (add --fine for 50/25 intervals on plots)
python3 [skill_dir]/figure_tools.py grid page-0002.jpg --out page-0002-grid.jpg

# 4. Crop one region (or pass --box twice to stack artwork + separated caption vertically)
python3 [skill_dir]/figure_tools.py crop page-0002.jpg --box 220,70,585,490 --trim --out fig-01.jpg

# 5. Batch-crop multiple figures or sub-panels from JSON
#    {"coords": "norm1000", "trim": false, "items": [{"src": "p2.jpg", "box": [220,70,585,290], "out": "fig1a.jpg"}]}
python3 [skill_dir]/figure_tools.py crop-batch crop-spec.json

# 6. Stitch cropped figures into a horizontal gallery
python3 [skill_dir]/figure_tools.py gallery fig-01.jpg fig-02.jpg --label "Figure 1" --label "Figure 2" --out gallery.jpg

# 7. Interpolate linear or log10 plot coordinates from JSON (with optional CSV export)
python3 [skill_dir]/figure_tools.py calibrate calibrate-spec.json --csv estimates.csv
```
