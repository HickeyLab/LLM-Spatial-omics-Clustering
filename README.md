# Evaluation of Clustering Methods and Large Language Models for Spatial Proteomic Cell Type Annotation

## Current manuscript figures

Browse the [current figures](figures/current_manuscript/PNG), their [captions](figures/current_manuscript/Figure_captions.txt), and the [current figure map](docs/figure_map.md). The [manifest](figures/current_manuscript/Figure_manifest.json) records the 20 manuscript artwork files and the [complete Figure 4](figures/current_manuscript/Figure_4_Complete.png). Figure S5 is supplied in parts A, B, and C.

Browse the [current supplementary tables](docs/supplementary_table_numbering.md) and the [Source Data](data/source_data/README.md) for tables moved out of the manuscript. The [Figure 4B benchmark record](figures/current_manuscript/Figure_4_benchmark.md) covers the eight HuBMAP donors and the 23 external cohorts displayed in the heatmap.

## Archived replay snapshot

The sections below describe the frozen B004 analyses. Figure and table references follow the November snapshot.

The B004 primary campaign comprises **220,082 cells, four clustering methods, four models, two marker-representation arms, 32 annotation sets, 128 accepted logical request items and 9,024 cluster predictions**. The [B004 study record](configs/annotation47_active_study.json) and [primary results](data/frozen/annotation47_results_20261111/manifest.json) define those publication inputs.

In B004, Leiden, FlowSOM, SpatialSort and PIXIE have 300, 299, 229 and 300 occupied clusters. FlowSOM used three complete shuffled passes, and the primary SpatialSort partition is seed 42 at sweep 100 with `dmh_iter=5`. Seed 43 remains a clustering sensitivity result. The annotation models are GPT-6 Astra, Claude Opus 5.5, Gemini 4 Argon and DeepSeek V4.1 Flash 1017.

### Figure reproduction

The [notebook index](notebooks/final_figures/README.md) describes frozen replay sources. The [display crosswalk](configs/manuscript_display_crosswalk.json) records current artwork hashes and links to related [native figure exports](figures/publication). The [B004 Leiden Noise-label sensitivity data](figures/current_manuscript/figure_s12_agreement_changes.csv) and [frozen results](data/frozen/b004_astra_noise_20261120/manifest.json) remain available.

### Annotation results and scoring

The means-plus-fractions arm supplies the benchmark. Reference agreement is calculated separately in the two fixed test regions and averaged equally; fixed-vocabulary macro-F1 averages all 28 label-specific F1 scores, assigning zero to absent classes, within each region before equal region weighting. Noise remains a valid label. The paired study subtracts means-only outcomes from means-plus-fractions outcomes. All final B004 primary annotation sets have complete cluster and cell delivery.

Across the 16 benchmark combinations, equal-test-region agreement ranges from **17.42% to 58.12%** and macro-F1 from **0.114 to 0.449**. Leiden–Astra has the highest agreement in these two regions. Adding fractions is associated with higher agreement in eight conditions and lower agreement in eight, with changes from **−10.25 to +6.50 percentage points**. These are descriptive single-run outcomes on existing B004 partitions, not estimates of repeated-call variability or generalization to new donors.

Figure 4 uses the Leiden–Astra pipeline selected for detailed presentation from the B004 benchmark results. Figure S1 retains Leiden–Opus 5.5 as a supplementary comparison. The three Figure 4 example clusters were selected by cell count before outcomes were inspected. Archived Figure S11 uses one accepted prediction per model, fixed model-order modal ties, and no reference-label filtering to select CD8+ T groups.

The [B004 presentation amendment](docs/revision/b004_astra_presentation_amendment_20261111.md) records this selection.

### Reviewer experiments

The [completed B004 reviewer package](configs/reviewer47_completed_publication_20261115.json) contains **71 completed sets, 284 accepted items and 20,076 cluster predictions**, including the primary benchmark. The completion adds a recovered 75-cluster DeepSeek–Leiden selected-means item and eight Astra control requests to the [November 11 snapshot](data/frozen/reviewer47_results_20261111/manifest.json).

Figure S10 and Tables S8a–d report the four marker representations. DeepSeek–Leiden selected means reaches **41.42% agreement and 0.3576 macro-F1** with all 300 cluster predictions delivered. Table S9 reports seven matched prompt contrasts. For Leiden–Astra, agreement was **58.12%** at baseline, **53.53%** with the method name and **51.43%** with measured neighborhood expression. The standalone Figure S2 shows reference agreement among retained cells in the two B004 test fields. Tables S12a–d summarize within-donor calibration. Tables S10 and S11 report the matched supervised classifiers and post-clustering K=100/200 coarsening.

The [completed execution record](docs/revision/reviewer47_completed_publication_20261115.md) documents the actual settings, routes, recoveries and known charges. The original [execution summary](docs/revision/reviewer47_execution_summary_20261111.json), [per-request settings](data/frozen/reviewer47_results_20261111/model_settings.json) and [physical-attempt accounting](data/frozen/reviewer47_results_20261111/logical_physical_accounting.json) describe the November 11 snapshot. Unresolved billing remains unknown.

The [offline B004 replay](docs/manuscript_reproduction.md#reviewer-controls-and-recalibration-replay) validates the pinned requests and saved visible responses and recomputes the scores without credentials or an H5AD file.

### Tables and offline reproduction

Table S7 is supplied as files containing the 12 clustering comparisons and 96 paired regional observations.

```bash
python3.12 -m pip install -r requirements-reviewer47.txt
python3.12 -B scripts/replay_completed_reviewer47.py --output outputs/reviewer47_completed_replay
```

Use a fresh output path for each run. The [reproduction guide](docs/manuscript_reproduction.md) also covers optional offline recalibration and figure generation.

## Archived evidence

[The checksum-indexed publication archive](data/historical/publication_before_primary47_20261109/index.json) preserves excluded figures and studies; stable experiment IDs remain in the [registry](configs/experiment_registry.json). Earlier reconstruction code and the immutable [revision release](https://github.com/HickeyLab/LLM-Spatial-omics-Clustering/releases/tag/revision-2026-10-30-v1) remain available as archival evidence. Those inputs do not define the current annotation figures or active manuscript claims. No archival release or frozen preparation was overwritten.
