# Figure 4 benchmark

The [combined score table](Figure_4_benchmark_scores.csv) contains every value plotted in Figure 4B. Scores are percentages. Empty supervised entries indicate that a matched benchmark score is unavailable. The cluster-majority upper bound gives the highest agreement with one reference label per frozen Leiden cluster under each row’s reference and scoring weights.

## HuBMAP donors

The eight donors use the Yang reference mapped to the shared 23-label vocabulary. Agreement gives equal weight to the eight eligible fields in each donor. The [HuBMAP annotation protocol](Figure_4B_protocol.md) records the Astra run, the frozen K=300 partitions and the 2,046,305 eligible cells. [Figure S16](PNG/Figure_S16.png) shows the donor-level agreement components.

B004 was the development donor. The four classical classifiers and Seurat used 47 markers and the 83,191 shared-23 eligible cells in the four frozen B004 training fields. STELLAR used all 90,296 native-vocabulary cells in the same training fields. Its native per-cell argmax was projected onto the shared vocabulary for scoring. The [supervised run record](hubmap_benchmark/README.md) gives the estimators and source inputs.

All six supervised methods were scored on all seven held-out donors, giving 42 comparisons. Each method used the same 1,843,085 eligible query cells across 56 fields and the same equal-field weights as Astra. The B004 row shows descriptive Astra agreement and its cluster-majority upper bound.

## External cohorts

The 23 external cohorts use the [archived cohort scores](external_benchmark/Figure_4C_scores.csv) and [Table S16 protocols](external_benchmark/Table_S16.csv). Each cohort retains its own eligible query cells, label set, frozen partition, supervision split and scoring weights. The [external benchmark record](external_benchmark/README.md) includes the expansion screening results.

## Rendering the artwork

The [renderer](render_figure_4.py) reads the aggregate score table and uses the archived Figure 4 artwork from commit `d5f0ab3`. It draws the heatmap and assembles the new figure from the retained workflow illustration and B008 spatial panel. The renderer requires Pillow and Arial fonts. Use `--font-dir` to specify the font directory when needed.

```sh
python figures/current_manuscript/render_figure_4.py --output /tmp/cell-masks-figure-4
```
