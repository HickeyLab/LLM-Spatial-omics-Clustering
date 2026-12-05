# Working revised manuscript figure map

The saved working revision contains four main figures and thirteen supplementary figures, S1–S13, in 20 artwork placements. The [display index](../configs/manuscript_display_crosswalk.json) and [artwork manifest](../figures/current_manuscript/Figure_manifest.json) record their hashes. The display index records the saved sources for the [captions](../figures/current_manuscript/Figure_captions.txt).

Figure 4 is available as one full-resolution image and as two manuscript artwork files. Figure S5 is supplied in parts A, B and C. Earlier replay links point to repository snapshots whose scoring and presentation can differ from the working revision.

The [Figure 4B benchmark record](../figures/current_manuscript/Figure_4_benchmark.md) links the heatmap scores, the HuBMAP annotation protocol and the external cohort protocols. The [HuBMAP donor scores](../figures/current_manuscript/Figure_4B_scores.csv) report agreement, the upper bound, and both disagreement components.

The [B004 Noise-label sensitivity data](../figures/current_manuscript/figure_s12_agreement_changes.csv) give the gains, losses to Noise and losses to other labels for each held-out field. The [earlier replay](../scripts/render_figure_s15.py) uses the frozen annotation sets.

Figures 3B–E and S7 use the December 2, 2026 DeepSeek V4.1 Flash 1017 rerun on Morph FP8. The rerun used the original prompts and model settings for 1,128 clusters across four methods. Figures 3B–C and S7 give the two original B004 test fields equal weight. Figure 3C displays fixed-23-label macro-F1 with a 0–0.75 color scale. Figure 3B–D use cells whose reference and predicted labels map to the 23-label vocabulary. Figure 3D pools retained cells across both fields. Figure 3E shows the predictions in B004-A-404. [Figure 3B–C scores](../figures/current_manuscript/figure_3_retained_scores.csv) · [Figure 3D recall](../figures/current_manuscript/figure_3d_retained_recall.csv) · [Figure S7 components](../figures/current_manuscript/figure_s7_agreement_components.csv)

| Manuscript figure | Panels | Current artwork | Replay or renderer |
| --- | --- | --- | --- |
| 1. Spillover compensation | A–F | [PNG](../figures/current_manuscript/PNG/Figure_1.png) | [figure_01_spillover_compensation.ipynb](../notebooks/final_figures/figure_01_spillover_compensation.ipynb) |
| 2. Unsupervised clustering benchmark | A–H | [PNG](../figures/current_manuscript/PNG/Figure_2.png) | [figure_02_clustering_method_benchmark.ipynb](../notebooks/final_figures/figure_02_clustering_method_benchmark.ipynb) |
| 3. Annotation benchmark | A–E | [PNG](../figures/current_manuscript/PNG/Figure_3.png) | [figure_03_llm_annotation_benchmark.ipynb](../notebooks/final_figures/figure_03_llm_annotation_benchmark.ipynb) |
| 4. HuBMAP and external cohort benchmark | A–C | [Complete Figure 4](../figures/current_manuscript/Figure_4_Complete.png) · [A–B](../figures/current_manuscript/PNG/Figure_4.png) · [C](../figures/current_manuscript/PNG/Figure_4_Continuation.png) | — |
| S1. Leiden–Opus confusion matrices | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S1.png) · [Source data](../figures/current_manuscript/figure_s1_source_data.md) | [Renderer](../figures/current_manuscript/render_figure_s1_other_predictions.py) · [Earlier notebook](../notebooks/final_figures/figure_s06_annotation_diagnostics.ipynb) |
| S2. Reference agreement among retained cells | — | [PNG](../figures/current_manuscript/PNG/Figure_S2.png) · [Plot data](../figures/current_manuscript/figure_s2_coverage.csv) | [Earlier replay notebook](../notebooks/final_figures/figure_s09_prompt_controls_and_calibration.ipynb) |
| S3. Cluster quality before and after compensation | A–C | [PNG](../figures/current_manuscript/PNG/Figure_S3.png) | [figure_s01_clustering_metrics.ipynb](../notebooks/final_figures/figure_s01_clustering_metrics.ipynb) |
| S4. Spatial changes after compensation | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S4.png) | [figure_s02_spatial_celltypes.ipynb](../notebooks/final_figures/figure_s02_spatial_celltypes.ipynb) |
| S5. Matching rules and matched-object compensation | A–C | [A](../figures/current_manuscript/PNG/Figure_S5_part_A.png) · [B](../figures/current_manuscript/PNG/Figure_S5_part_B.png) · [C](../figures/current_manuscript/PNG/Figure_S5_part_C.png) · [Source data](../figures/current_manuscript/figure_s5_source_data.md) | [Earlier replay](../notebooks/final_figures/figure_s03_matching_and_compensation.ipynb) |
| S6. Reference cell types and clustering performance | A–C | [PNG](../figures/current_manuscript/PNG/Figure_S6.png) | [figure_s04_reference_and_clustering_diagnostics.ipynb](../notebooks/final_figures/figure_s04_reference_and_clustering_diagnostics.ipynb) |
| S7. Reference-agreement decomposition | Unlettered | [PNG](../figures/current_manuscript/PNG/Figure_S7.png) | [figure_s07_agreement_decomposition.ipynb](../notebooks/final_figures/figure_s07_agreement_decomposition.ipynb) |
| S8. Marker representation controls | A–D | [PNG](../figures/current_manuscript/PNG/Figure_S8.png) | [figure_s08_marker_representation_controls.ipynb](../notebooks/final_figures/figure_s08_marker_representation_controls.ipynb) |
| S9. 28-label and 23-label vocabulary comparison | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S9.png) | — |
| S10. Reference maps across 64 tissue regions | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S10.png) | [Renderer](../figures/current_manuscript/render_figure_s10_legend.py) |
| S11. Paired reference label agreement | Unlettered | [PNG](../figures/current_manuscript/PNG/Figure_S11.png) · [Source data](../figures/current_manuscript/figure_s11_reference_agreement.csv) | [Renderer](../figures/current_manuscript/render_figure_s11.py) |
| S12. Leiden cluster-count sensitivity | A–B | [PNG](../figures/current_manuscript/PNG/Figure_S12.png) | — |
| S13. Repeatability at K=300 | Unlettered | [PNG](../figures/current_manuscript/PNG/Figure_S13.png) | — |

[Native exports](../figures/publication) and [reproduction instructions](manuscript_reproduction.md) describe earlier scoring and artwork snapshots.
