# Figure 4 benchmark

The [combined score table](Figure_4_benchmark_scores.csv) contains every value plotted in Figure 4B. Scores are percentages. Both blocks use GPT-6.3 Astra at maximum reasoning with all feature means. The [unrounded Astra scores](Figure_4B_astra.json) give 63.48% across eight donors, 63.78% across the seven held-out donors and 70.67% across 23 external cohorts. Average before rounding to two decimals. The cluster-majority upper bound gives the highest agreement with one reference label per frozen Leiden cluster under each row’s reference and scoring weights.

## HuBMAP donors

The [HuBMAP scoring record](../../docs/hubmap25.md) includes ITLN+ Epithelial and PDPN+ Stromal as distinct labels.

For all eight donors, we used the expert-curated labels stored in `obs/cell_type_update` in the processed HuBMAP H5AD. As in [Miao et al.](https://www.biorxiv.org/content/10.64898/2026.04.18.719315v1), we assigned cell types from the marker representation of each cluster and reviewed the staining in the raw CODEX images. We refined mixed clusters by splitting them or applying manual gates. These labels provide a common reference for scoring. Clustering also contributed to the reference, so agreement alone cannot establish a cell’s biological identity.

We mapped the original 28 labels to the 25-label vocabulary for scoring. Agreement gives equal weight to the eight eligible fields in each donor. The [HuBMAP annotation protocol](Figure_4B_protocol.md) records the Astra run, the frozen K=300 partitions and the 2,103,663 cells evaluated. The [HuBMAP donor scores](Figure_4B_scores.csv) report agreement, the gap to the upper bound, and disagreement remaining at the bound.

B004 was the development donor. For the seven-donor transfer comparison, the four classical classifiers and Seurat used 47 markers and the 86,431 cells whose reference labels mapped to the 25-label vocabulary in the four frozen B004 training fields. STELLAR used all 90,296 cells in the 28-label vocabulary in the same training fields. Its native per-cell argmax was projected onto the 25-label vocabulary for scoring. The [supervised run record](hubmap_benchmark/README.md) gives the estimators and source inputs.

All six supervised classifiers were scored on all seven held-out donors, giving 42 comparisons. Each method used the same 1,894,076 query cells evaluated across 56 fields and the same equal-field weights as Astra.

The B004 row shows descriptive Astra agreement, its cluster-majority upper bound, and a reciprocal supervised comparison. The six classifiers trained on four labeled B005 fields and scored the same 209,587 B004 cells evaluated across eight fields. The classical classifiers and Seurat used the 101,751 B005 training cells whose reference labels mapped to the 25-label vocabulary. STELLAR used 103,328 training cells in the 28-label vocabulary from the same B005 fields and mapped its predictions to the 25-label vocabulary. The seven-donor averages exclude the reciprocal row.

## External cohorts

The 23 external cohorts use the [cohort scores](external_benchmark/Figure_4C_scores.csv) and [Table S8 protocols](external_benchmark/Table_S8.csv). Each cohort uses its own query evaluation set, label set, frozen partition, supervision split and scoring weights. The Barrett’s esophagus and tonsil classifiers used the 44 released marker values and the other specimen as the labeled reference. The [external benchmark record](external_benchmark/README.md) gives the reciprocal transfer protocol and expansion screening results.

## Rendering the artwork

The [renderer](render_figure_4.py) rebuilds the score panel and assembles Figure 4 from the retained workflow illustration and the B008 spatial maps. Panel C uses HuBMAP dataset `HBM245.NHMB.685` and the first GPT-6.3 Astra run from panel B. In this sigmoid colon region, 14,876 of 19,486 labels matched the reference (76.34%). The renderer requires Pillow and Arial fonts. Use `--font-dir` to select the font directory.

```sh
python figures/current_manuscript/render_figure_4.py --output /tmp/cell-masks-figure-4
```
