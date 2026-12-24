# Working revised manuscript figure map

The saved working revision contains four main figures and twelve supplementary figures, S1–S12, in 19 artwork placements. The [display index](../configs/manuscript_display_crosswalk.json) and [artwork manifest](../figures/current_manuscript/Figure_manifest.json) record their hashes. The display index records the saved sources for the [captions](../figures/current_manuscript/Figure_captions.txt).

Figure 4 is available as one full-resolution image and as two manuscript artwork files. Figure S5 is supplied in parts A, B and C. Use the **Current artwork** column to view the saved working revision. A renderer may assemble saved artwork or redraw plots from released values. A replay recomputes analyses from saved inputs. Native notebooks use stable identifiers and may reconstruct an earlier snapshot with different labels or artwork. The [reproduction guide](manuscript_reproduction.md) lists the inputs for each route.

The [25-label scoring record](hubmap25.md) supplies current results and replay instructions. See [rendering instructions for S1, S5 and S8](#rendering-s1-s5-and-s8) below. The [previous release](https://github.com/HickeyLab/LLM-Spatial-omics-Clustering/tree/7a3e833/figures/current_manuscript) preserves the older renderers and their matching data.

The [Figure 4B benchmark record](../figures/current_manuscript/Figure_4_benchmark.md) links the heatmap scores, HuBMAP annotation protocol, external cohort protocols and Figure 4C region selection. The print renderer uses the current B006 map for panel C. The [HuBMAP donor scores](../figures/current_manuscript/Figure_4B_scores.csv) report agreement, the upper bound, and both disagreement components.

The [Noise sensitivity counts](../figures/current_manuscript/figure_s12_agreement_changes.csv) cover four archived Astra calls. The filename predates figure renumbering. The current [Figure S12](hubmap25/consistency.csv) compares the three new annotation runs.

The [GPT-6.3 Astra rerun](hubmap25/b004/astra63) supplies the all-marker results in Figures 3, S2, S7 and S8. The [selected-marker rerun](hubmap25/b004/astra63/control_requests.csv) used the same model and maximum reasoning for both selected-marker columns in Figure S8C. The [B004 predictions](../data/frozen/annotation47_results_20261111/cluster_predictions.csv) supply the same 1,128 DeepSeek assignments for means and positive fractions across Figures 3, S7 and S8 and Table S3. Figures 3B–C and S7 give the two B004 test fields equal weight. Figure 3C displays fixed-25-label macro-F1 with a 0–0.80 color scale. Panels 3B–E exclude cells labeled Noise in the reference and predictions of Noise. Panels B and C use the `retained` and `retained_macro_f1` columns. For each cell type, panel D divides correct predictions by the number of retained cells pooled across both regions. Figure S7 includes all 63,862 eligible cells as a sensitivity analysis. The [map renderer](../figures/current_manuscript/b004_maps.py) uses the same coordinates and 1 mm scale for all five B004-A-404 maps. Each model map omits predictions of Noise. The reference map shows all 33,262 eligible cells. [Figure 3B–C scores](../figures/current_manuscript/figure_3_retained_scores.csv) · [Figure 3D recall](../figures/current_manuscript/figure_3d_leiden_recall.csv) · [Recall counts](../figures/current_manuscript/figure_3d_retained_recall.csv) · [Figure S7 components](../figures/current_manuscript/figure_s7_agreement_components.csv)

| Manuscript figure | Panels | Current artwork | Reproduction and inputs |
| --- | --- | --- | --- |
| 1. Spillover compensation | A–F | [PNG](../figures/current_manuscript/PNG/Figure_1.png) | [Scoring and inputs](hubmap25.md) |
| 2. Unsupervised clustering benchmark | A–H | [PNG](../figures/current_manuscript/PNG/Figure_2.png) | [Scoring and inputs](hubmap25.md) |
| 3. Benchmarking LLM annotation across four clustering methods | A–E | [PNG](../figures/current_manuscript/PNG/Figure_3.png) | [Scoring and inputs](hubmap25.md) |
| 4. HuBMAP and external cohort benchmark | A–C | [Complete Figure 4](../figures/current_manuscript/Figure_4_Complete.png) · [A–B](../figures/current_manuscript/PNG/Figure_4.png) · [C](../figures/current_manuscript/PNG/Figure_4_Continuation.png) | [Scoring and inputs](hubmap25.md) |
| S1. Leiden–Opus confusion matrices | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S1.png) · [Source data](../figures/current_manuscript/figure_s1_source_data.md) | [Scoring and inputs](hubmap25.md) |
| S2. Reference agreement among retained cells | — | [PNG](../figures/current_manuscript/PNG/Figure_S2.png) · [Plot data](../figures/current_manuscript/figure_s2_coverage.csv) | [Scoring and inputs](hubmap25.md) |
| S3. Cluster quality before and after compensation | A–C | [PNG](../figures/current_manuscript/PNG/Figure_S3.png) | [Archived regional metrics](../data/frozen/publication_design/figureS1_archived_metrics.csv) · [Duke record 565](../data/README.md#external-measurements) · [figure_s01_clustering_metrics.ipynb](../notebooks/final_figures/figure_s01_clustering_metrics.ipynb) |
| S4. Spatial changes after compensation | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S4.png) | [Scoring and inputs](hubmap25.md) |
| S5. Matching rules and matched-object compensation | A–C | [A](../figures/current_manuscript/PNG/Figure_S5_part_A.png) · [B](../figures/current_manuscript/PNG/Figure_S5_part_B.png) · [C](../figures/current_manuscript/PNG/Figure_S5_part_C.png) · [Source data](../figures/current_manuscript/figure_s5_source_data.md) | Render A–C from [released values](../figures/current_manuscript/figure_s5_source_data.md). Earlier full replay uses external data · [figure_s03_matching_and_compensation.ipynb](../notebooks/final_figures/figure_s03_matching_and_compensation.ipynb) |
| S6. Reference cell types and clustering performance | A–C | [PNG](../figures/current_manuscript/PNG/Figure_S6.png) | [Scoring and inputs](hubmap25.md) |
| S7. Reference-agreement decomposition | Unlettered | [PNG](../figures/current_manuscript/PNG/Figure_S7.png) | [Scoring and inputs](hubmap25.md) |
| S8. Comparison of four marker representations for LLM annotation of B004 clusters | A–D | [PNG](../figures/current_manuscript/PNG/Figure_S8.png) | [Scoring and inputs](hubmap25.md) |
| S9. Changes in Astra reference agreement under the 28-label and 25-label vocabularies | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S9.png) | [Scoring and inputs](hubmap25.md) |
| S10. Reference maps across 64 tissue regions | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S10.png) | [Scoring and inputs](hubmap25.md) |
| S11. Sensitivity of Astra annotation to the number of Leiden clusters across eight HuBMAP donors | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S11.png) | [Scoring and inputs](hubmap25.md) |
| S12. Reference agreement across three independent Astra annotation runs at K=300 | Unlettered | [PNG](../figures/current_manuscript/PNG/Figure_S12.png) | [Scoring and inputs](hubmap25.md) |

[Native exports](../figures/publication) and [reproduction instructions](manuscript_reproduction.md) describe earlier scoring and artwork snapshots.

## Final manuscript typography

[The print renderer](../figures/current_manuscript/render_print_figures.py) uses the width of each image in the manuscript PDF. Figures 1–4 and S1–S12 use 6 pt Arial regular. Only panel letters use bold, set in 8 pt Arial. Text is black except for the color-coded vote counts in Figure S2 and the mean label in Figure S11A. The renderer makes room for the labels by increasing row spacing in the Figure 2F and 2H heatmaps and the Figure 3E legend. Figure S6 uses wider spacing between the dot rows in A and a consistent gap below each axis for the angled method labels in C. The [manifest](../figures/current_manuscript/Figure_manifest.json) records each target width in points. Changing a placement width changes the effective type sizes proportionally.

Run from a checkout with commit `194d0fb4b4a3fc1897bf65a504a65ea7382bc701` available. This commit supplies the base artwork. The renderer redraws the Figure 3 heatmaps and maps, the Figure S7 bars, and uses the deposited B006 panel in Figure 4C. Use Python 3.12, Pillow 13.0.0, NumPy 2.5.5, pandas 3.1.2, Matplotlib 3.11.2 and ReportLab 5.2.0. The [supplementary chart renderer](../figures/current_manuscript/supplement_charts.py) uses Poppler 26.11.0 (`pdftoppm` on the command path) to rasterize the charts. Set `FIGURE_FONT_DIR` to the folder containing `Arial.ttf` and `Arial Bold.ttf` if they are outside the macOS Supplemental fonts folder.

```sh
python figures/current_manuscript/render_print_figures.py --output outputs/print
```

The command writes the 19 placements, the assembled Figure 4 and a crop of Figure 4B. The renderer checks clipping and collisions using rendered glyph masks on fixed artwork and text bounds on charts. Inspect the final PDF after inserting the images. S6A follows the [47 marker names](../data/frozen/clustering47_primary_20261108/marker_columns.json) in the order recorded for each cell type in the [B004 profiles](hubmap25/profiles.csv).

## Earlier notebook sources

The following links use current figure numbers. The notebooks retain their original numbering and scoring conventions. Use the current captions and scoring record above to interpret the current values.

[1](../notebooks/final_figures/figure_01_spillover_compensation.ipynb) · [2](../notebooks/final_figures/figure_02_clustering_method_benchmark.ipynb) · [3](../notebooks/final_figures/figure_03_llm_annotation_benchmark.ipynb) · [S1](../notebooks/final_figures/figure_s06_annotation_diagnostics.ipynb) · [S2](../notebooks/final_figures/figure_s09_prompt_controls_and_calibration.ipynb) · [S3](../notebooks/final_figures/figure_s01_clustering_metrics.ipynb) · [S4](../notebooks/final_figures/figure_s02_spatial_celltypes.ipynb) · [S5](../notebooks/final_figures/figure_s03_matching_and_compensation.ipynb) · [S6](../notebooks/final_figures/figure_s04_reference_and_clustering_diagnostics.ipynb) · [S7](../notebooks/final_figures/figure_s07_agreement_decomposition.ipynb) · [S8](../notebooks/final_figures/figure_s08_marker_representation_controls.ipynb)

## Rendering S1, S5 and S8

Run these commands from the repository root in the print environment above.

```sh
python figures/current_manuscript/render_figure_s1.py --output outputs/Figure_S1.png
python figures/current_manuscript/render_figure_s5.py --output outputs
python figures/current_manuscript/render_figure_s8_retained_scores.py --output outputs/Figure_S8.png
```

[S1](../figures/current_manuscript/render_figure_s1.py) pools 63,862 eligible B004 test cells. Predictions of Noise appear in the last column. [S5](../figures/current_manuscript/render_figure_s5.py) draws A from [shared-object counts](../data/frozen/publication_design/figureS3_population.csv) and B and C from paired regional and cell-type summaries. The matching rates in A are independent of the label vocabulary. [S8](../figures/current_manuscript/render_figure_s8_retained_scores.py) shows agreement for all eligible cells and for retained cells in each of the 64 conditions. Agreement averages the two regions equally. The percentage retained is 100 × the number of cells left after excluding predictions of Noise divided by 63,862.

## Figure S9 and rounded heatmap labels

Run `python figures/current_manuscript/render_figure_s9.py --output outputs/Figure_S9.png` in the same plotting environment. The [S9 renderer](../figures/current_manuscript/render_figure_s9.py) checks both differences in the [64 regional records](hubmap25/Figure_S9.csv) and averages the eight donors equally for each location.

The [shared heatmap renderer](../figures/current_manuscript/supplement_charts.py) displays rounded zeros without a sign. S5C uses two decimal places and S9 uses one. The color scales and averages use the original values.
