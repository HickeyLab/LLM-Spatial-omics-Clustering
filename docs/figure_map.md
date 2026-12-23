# Working revised manuscript figure map

The saved working revision contains four main figures and twelve supplementary figures, S1–S12, in 19 artwork placements. The [display index](../configs/manuscript_display_crosswalk.json) and [artwork manifest](../figures/current_manuscript/Figure_manifest.json) record their hashes. The display index records the saved sources for the [captions](../figures/current_manuscript/Figure_captions.txt).

Figure 4 is available as one full-resolution image and as two manuscript artwork files. Figure S5 is supplied in parts A, B and C. Use the **Current artwork** column to view the saved working revision. A renderer may assemble saved artwork or redraw plots from released values. A replay recomputes analyses from saved inputs. Native notebooks use stable identifiers and may reconstruct an earlier snapshot with different labels or artwork. The [reproduction guide](manuscript_reproduction.md) lists the inputs for each route.

The [25-label scoring record](hubmap25.md) supplies current results and replay instructions. See [rendering instructions for S1, S5 and S8](#rendering-s1-s5-and-s8) below. The [previous release](https://github.com/HickeyLab/LLM-Spatial-omics-Clustering/tree/7a3e833/figures/current_manuscript) preserves the older renderers and their matching data.

The [Figure 4B benchmark record](../figures/current_manuscript/Figure_4_benchmark.md) links the heatmap scores, the HuBMAP annotation protocol and the external cohort protocols. The [HuBMAP donor scores](../figures/current_manuscript/Figure_4B_scores.csv) report agreement, the upper bound, and both disagreement components.

The [Noise sensitivity counts](../figures/current_manuscript/figure_s12_agreement_changes.csv) cover four archived Astra calls. The filename predates figure renumbering. The current [Figure S12](hubmap25/consistency.csv) compares the three new annotation runs.

Figures 3B–E and S7 use the December 2, 2026 DeepSeek V4.1 Flash 1017 rerun on Morph FP8. The rerun used the original prompts and model settings for 1,128 clusters across four methods. Figures 3B–C and S7 give the two original B004 test fields equal weight. Figure 3C displays fixed-25-label macro-F1 with a 0–0.80 color scale. Figure 3B–D include all 63,862 cells with eligible reference labels. Predictions of Noise count as disagreements. Figure 3D divides correct predictions by all eligible cells of each reference type pooled across both fields. Figure 3E shows the predictions in B004-A-404. [Figure 3B–C scores](../figures/current_manuscript/figure_3_retained_scores.csv) · [Figure 3D recall](../figures/current_manuscript/figure_3d_leiden_recall.csv) · [Recall counts and sensitivity analysis](../figures/current_manuscript/figure_3d_retained_recall.csv) · [Figure S7 components](../figures/current_manuscript/figure_s7_agreement_components.csv)

| Manuscript figure | Panels | Current artwork | Reproduction and inputs |
| --- | --- | --- | --- |
| 1. Spillover compensation | A–F | [PNG](../figures/current_manuscript/PNG/Figure_1.png) | [Scoring and inputs](hubmap25.md) |
| 2. Unsupervised clustering benchmark | A–H | [PNG](../figures/current_manuscript/PNG/Figure_2.png) | [Scoring and inputs](hubmap25.md) |
| 3. Benchmarking LLM annotation across four clustering methods | A–E | [PNG](../figures/current_manuscript/PNG/Figure_3.png) | [Scoring and inputs](hubmap25.md) |
| 4. HuBMAP and external cohort benchmark | A–C | [Complete Figure 4](../figures/current_manuscript/Figure_4_Complete.png) · [A–B](../figures/current_manuscript/PNG/Figure_4.png) · [C](../figures/current_manuscript/PNG/Figure_4_Continuation.png) | [Scoring and inputs](hubmap25.md) |
| S1. Leiden–Opus confusion matrices | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S1.png) · [Source data](../figures/current_manuscript/figure_s1_source_data.md) | [Scoring and inputs](hubmap25.md) |
| S2. Reference agreement among retained cells | — | [PNG](../figures/current_manuscript/PNG/Figure_S2.png) · [Plot data](../figures/current_manuscript/figure_s2_coverage.csv) | [Scoring and inputs](hubmap25.md) |
| S3. Cluster quality before and after compensation | A–C | [PNG](../figures/current_manuscript/PNG/Figure_S3.png) | External data · [Duke record 565](../data/README.md#external-measurements) · [figure_s01_clustering_metrics.ipynb](../notebooks/final_figures/figure_s01_clustering_metrics.ipynb) |
| S4. Spatial changes after compensation | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S4.png) | [Scoring and inputs](hubmap25.md) |
| S5. Matching rules and matched-object compensation | A–C | [A](../figures/current_manuscript/PNG/Figure_S5_part_A.png) · [B](../figures/current_manuscript/PNG/Figure_S5_part_B.png) · [C](../figures/current_manuscript/PNG/Figure_S5_part_C.png) · [Source data](../figures/current_manuscript/figure_s5_source_data.md) | Render B–C from [released values](../figures/current_manuscript/figure_s5_source_data.md). Earlier full replay uses external data · [figure_s03_matching_and_compensation.ipynb](../notebooks/final_figures/figure_s03_matching_and_compensation.ipynb) |
| S6. Reference cell types and clustering performance | A–C | [PNG](../figures/current_manuscript/PNG/Figure_S6.png) | [Scoring and inputs](hubmap25.md) |
| S7. Reference-agreement decomposition | Unlettered | [PNG](../figures/current_manuscript/PNG/Figure_S7.png) | [Scoring and inputs](hubmap25.md) |
| S8. Comparison of four marker representations for LLM annotation of B004 clusters | A–D | [PNG](../figures/current_manuscript/PNG/Figure_S8.png) | [Scoring and inputs](hubmap25.md) |
| S9. Changes in Astra reference agreement under the 28-label and 25-label vocabularies | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S9.png) | [Scoring and inputs](hubmap25.md) |
| S10. Reference maps across 64 tissue regions | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S10.png) | [Scoring and inputs](hubmap25.md) |
| S11. Sensitivity of Astra annotation to the number of Leiden clusters across eight HuBMAP donors | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S11.png) | [Scoring and inputs](hubmap25.md) |
| S12. Reference agreement across three independent Astra annotation runs at K=300 | Unlettered | [PNG](../figures/current_manuscript/PNG/Figure_S12.png) | [Scoring and inputs](hubmap25.md) |

[Native exports](../figures/publication) and [reproduction instructions](manuscript_reproduction.md) describe earlier scoring and artwork snapshots.

## Figure 3 scores

Use the source PNG from commit `257f3b3` for the unchanged workflow and tissue maps. The [renderer](../figures/current_manuscript/render_figure_3.py) plots the `fixed` and `macro_f1` columns for B–C. It calculates D from `correct / cells` for each reference label. The `retained` scores and `kept` counts record the sensitivity analysis after excluding predictions of Noise.

```sh
mkdir -p outputs
git show 257f3b33397791d443a005b5c6bab72b4e9dd3ec:figures/current_manuscript/PNG/Figure_3.png > outputs/Figure_3_source.png
python figures/current_manuscript/render_figure_3.py --source outputs/Figure_3_source.png --output outputs/Figure_3.png --recall outputs/figure_3d_leiden_recall.csv
```

## Figure 3A and S6A labels

The [label renderer](../figures/current_manuscript/render_marker_labels.swift) uses the original plots from commit `7d736af`. It checks the source hashes before typesetting the workflow labels in Figure 3A and the color key and x-axis in Figure S6A. The axis follows the [47 marker names](../data/frozen/clustering47_primary_20261108/marker_columns.json) in the order recorded for each cell type in the [B004 profiles](hubmap25/profiles.csv). Run `swift figures/current_manuscript/render_marker_labels.swift outputs/labels` on macOS with Arial installed and the source commit available locally.

## Supplementary figure headings

Only panel letters use bold type. The [heading renderer](../figures/current_manuscript/render_regular_headings.py) sets the cell types in S4, tissue headings in S10, donor and metric headings in S11, and run headings in S12 in regular DejaVu Sans. It checks the source images at commit `bc050f7` and verifies that all pixels outside the heading boxes stay unchanged. The S8 renderer below sets the model names directly from the plot source.

With that commit available locally, use Python 3.12, Matplotlib 3.11.2, NumPy 2.5.5 and Pillow 13.0.0 from the repository root.

```sh
python figures/current_manuscript/render_regular_headings.py --output outputs/labels
```

## Earlier notebook sources

The following links use current figure numbers. The notebooks retain their original numbering and scoring conventions. Use the current captions and scoring record above to interpret the current values.

[1](../notebooks/final_figures/figure_01_spillover_compensation.ipynb) · [2](../notebooks/final_figures/figure_02_clustering_method_benchmark.ipynb) · [3](../notebooks/final_figures/figure_03_llm_annotation_benchmark.ipynb) · [S1](../notebooks/final_figures/figure_s06_annotation_diagnostics.ipynb) · [S2](../notebooks/final_figures/figure_s09_prompt_controls_and_calibration.ipynb) · [S3](../notebooks/final_figures/figure_s01_clustering_metrics.ipynb) · [S4](../notebooks/final_figures/figure_s02_spatial_celltypes.ipynb) · [S5](../notebooks/final_figures/figure_s03_matching_and_compensation.ipynb) · [S6](../notebooks/final_figures/figure_s04_reference_and_clustering_diagnostics.ipynb) · [S7](../notebooks/final_figures/figure_s07_agreement_decomposition.ipynb) · [S8](../notebooks/final_figures/figure_s08_marker_representation_controls.ipynb)

## Rendering S1, S5 and S8

Run these commands from the repository root with Python 3.12, NumPy, pandas and Matplotlib. The plots use DejaVu Sans. Figure 3 also requires Pillow.

```sh
python figures/current_manuscript/render_figure_s1.py --output outputs/Figure_S1.png
python figures/current_manuscript/render_figure_s5.py --output outputs
python figures/current_manuscript/render_figure_s8_retained_scores.py --output outputs/Figure_S8.png
```

[S1](../figures/current_manuscript/render_figure_s1.py) pools 63,862 eligible B004 test cells. Predictions of Noise appear in the last column. [S5](../figures/current_manuscript/render_figure_s5.py) redraws panels B and C from paired regional and cell-type summaries. Panel A reports matching rates independent of the label vocabulary. [S8](../figures/current_manuscript/render_figure_s8_retained_scores.py) shows agreement for all eligible cells and for retained cells in each of the 64 original conditions. Agreement averages the two regions equally. The percentage retained is 100 × the number of cells left after excluding predictions of Noise divided by 63,862.
