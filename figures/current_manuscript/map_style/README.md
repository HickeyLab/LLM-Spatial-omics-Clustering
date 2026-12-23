# Map borders and scale bars

These instructions describe the earlier artwork. The [current Figure 3E renderer](../b004_maps.py) uses a 553-pixel horizontal centroid span and a 147-pixel scale bar for 1 mm in the 3,960-pixel print artwork. For the current Figure 4C, use the [B006 map renderer and scale calibration](../Figure_4_benchmark.md#rendering-the-artwork).

The five map updates use the figure PNGs from commit `9d072e9`. The images retain their raster dimensions and map orientations. The 3E lower row and legend shift down 25 artwork pixels to make room for the shared scale. Elements outside the edited areas, including the Figure 3C unit-scale plot, retain their original pixels.

Figures 2C and 3E show B004-A-404. The same field appears in the Figure S10B companion crops. Its nominal acquisition calibration is 0.37744 µm per source pixel, so 1 mm spans approximately 2,649.43 source pixels. Registration of source centroids to each placed map gives artwork lengths of 70.94 pixels in 2C and 62.69 in 3E. The bars use the nearest whole-pixel widths, 71 and 63 pixels. The different lengths reflect the panels' different raster magnifications. The S10 atlas calibration verification used the HuBMAP raw image accession HBM934.KLGL.584.

Figure 4C retains its 2,000-native-pixel scale, S4 its 2,000-source-coordinate-unit scale, and S10A its 0.75 mm scale. Figure S10B retains the original 200 µm insets. The S10 renderer checks all 64 atlas map interiors and the four companion crop interiors against the input.

Use Python with NumPy, Pillow, and Arial Regular. Run these commands from the repository root. Replace the font path with the local Arial file as needed.

```sh
base=9d072e9
package=figures/current_manuscript
inputs="$(mktemp -d)"
output="$(mktemp -d)"
font=/System/Library/Fonts/Supplemental/Arial.ttf

for file in Figure_2.png Figure_3.png Figure_4_Continuation.png Figure_S4.png Figure_S10.png; do
    git show "$base:$package/PNG/$file" > "$inputs/$file"
done

python3 "$package/map_style/render_main_maps.py" "$inputs" "$output/main" --font "$font"
python3 "$package/map_style/render_s4.py" "$inputs/Figure_S4.png" "$output/Figure_S4.png" --font "$font"
python3 "$package/map_style/render_s10.py" "$inputs/Figure_S10.png" "$output/s10"
```

The vocabulary legend edits for Figures 3E and S10 use the published figures from commit `6ec04f8`. Run `python3 figures/current_manuscript/map_style/render_vocabulary_labels.py OUTPUT_DIRECTORY` from the repository root with Pillow and Arial Regular. The renderer checks the source checksums and the bounds of both text replacements.
