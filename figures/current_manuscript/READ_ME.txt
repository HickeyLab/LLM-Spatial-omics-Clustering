Working revised manuscript figures

The four main figures and thirteen supplementary figures (S1–S13) use 20 artwork PNGs. Panels A–B and C of Figure 4 appear on the same manuscript page. Figure_4_Complete.png assembles them at full resolution. Figure S5 is supplied in parts A, B and C.

The previously verified manuscript PDF and its page assignments are recorded in Figure_manifest.json.

Artwork uses regular 5.5 pt Arial for text including condition, model, method, and group labels. Panel letters and designated bold panel titles use 8 pt Arial Bold. Sizes are measured at the recorded manuscript placement width. Figure S5 uses a common placement width and aligned panel-letter and method-grid origins for parts A–C.

Figure_manifest.json records the caption-file checksum, each PNG checksum, and the match to its placement in the saved manuscript. When verified higher-resolution artwork is available, the package retains those original file bytes. The manifest identifies placements that use the exact embedded PNG. Figure_inventory.csv lists the files and dimensions.

To reproduce the Figure 3C unit scale, extract PNG/Figure_3.png from commit cac950e under figures/current_manuscript and pass it to render_figure_3c_f1.py with an output path. The renderer preserves the other panels.

The rendering scripts in map_style reproduce the map frames and scale bars in Figures 2C, 3E, 4C, S4, and S10 from the prior figure PNGs.

Figure_4_benchmark_scores.csv contains the values for the HuBMAP and external heatmap blocks. Figure_4_benchmark.md links the score sources and describes the matched supervised comparisons.

Figure S11 uses the donor counts and agreement percentages in figure_s11_reference_agreement.csv. The renderer takes that CSV and the output PNG path as arguments.

The display index and figure map are at ../../configs/manuscript_display_crosswalk.json and ../../docs/figure_map.md. Earlier native exports and replay instructions describe previous snapshots.
