# Reproduce the retained manuscript

See the [25-label replay](hubmap25.md) for the current HuBMAP results. Earlier replays retain their original vocabularies.

The [figure map](figure_map.md), [display crosswalk](../configs/manuscript_display_crosswalk.json) and [table index](supplementary_table_numbering.md) define the current manuscript figures and tables. The [B004 primary annotation bank](../data/frozen/annotation47_results_20261111/manifest.json) and [primary clustering manifest](../data/frozen/clustering47_primary_20261108/manifest.json) preserve the November results and inputs. Figure S6A displays [25 reference cell types across 47 markers](hubmap25/profiles.csv) for 209,587 B004 cells. The [earlier reference-profile manifest](../data/frozen/reference47_profiles_20261110/manifest.json) preserves the 27 non-Noise categories before mapping. The scoring replays below run offline after dependency installation. They use saved model outputs and frozen clustering assignments. Optional recalibration fits use the frozen development data. Use the [environment guide](environments.md) to select the right dependency file.

## Current scoring replay

Use the [25-label replay](hubmap25.md) for the current manuscript. The [GPT-6.3 Astra answers](hubmap25/b004/astra63) cover 32 all-marker requests, 32 selected-marker requests and eight matched prompt controls. The replay also refits the calibration models for Figure S2. The two Astra controls in Table S5 share the blinded Leiden baseline from Figure 3.

## November scoring replay

Use Python 3.12 with `requirements-publication-figures.txt`. The scoring replay itself uses NumPy and pandas. Copy the frozen inputs to an ignored output directory so immutable source files remain intact:

```bash
mkdir -p outputs/manuscript_replay
cp -R data/frozen/annotation47_results_20261111 outputs/manuscript_replay/annotation47_replay
python3.12 scripts/revision/score_annotation47_completed.py --replay --output outputs/manuscript_replay/annotation47_replay
```

Use a fresh output directory for each replay. The canonical accepted bank contains 128 logical request items and 9,024 cluster labels across 32 method/model/arm sets. Exact `(File_ID, ID)` joins retain all 220,082 cells. Primary scores use the 28 labels including Noise and weight the two fixed test regions equally. Fixed-vocabulary macro-F1 assigns zero to absent classes within each region before averaging. Missing or invalid predictions remain in the planned denominator; all final sets were delivered completely. The replay reconstructs cell predictions, regional/pooled metrics, paired contrasts, per-type values, confusion matrices, cluster-bound decompositions and four-method model-consensus CD8+ T profiles.

[The verification record](../data/frozen/annotation47_results_20261111/verification.json) documents source and join checks. [November execution metadata](revision/reviewer47_execution_summary_20261111.json) records the actual transports, output ceilings, seeds and amendments, separate from the unchanged disabled preparation. A single accepted output does not imply a single physical generation. Invalid attempts, recoveries, usage and uncertain charge holds remain in the pinned source receipts.

## Reviewer controls and recalibration replay

The [completed B004 package](revision/reviewer47_completed_publication_20261115.md) contains 71 completed sets, 284 accepted logical requests and 20,076 cluster predictions. It includes the 32-set primary benchmark, the recovered 75-cluster DeepSeek–Leiden selected-means item and eight native OpenAI Batch requests for the two Leiden–Astra controls.

Use the [README quickstart](../README.md#replay-the-b004-benchmark) to clone the repository. Run these commands from the checkout root.

```bash
python3.12 -m venv .venv-replay
source .venv-replay/bin/activate
python -m pip install -r requirements-reviewer47.txt
python -B scripts/replay_completed_reviewer47.py \
  --output outputs/manuscript_replay/reviewer47_completed_replay
```

Use a fresh output path. The replay checks the immutable manifests, re-parses the saved visible answers and recomputes scores for the 69 base conditions and two Astra extensions. It writes the completed counts and verification to `verification.json` and the November 11 replay to `original_snapshot/`. The [complete score table](../data/frozen/astra_prompt_controls_results_20261115/set_metrics.csv) and [seven matched contrasts](../data/frozen/astra_prompt_controls_results_20261115/control_contrasts.csv) record the expected values. The replay uses saved inputs and requires no local H5AD or API key.

The replay above scores the B004 benchmark under the 28-label vocabulary. [Current Table S5](tables/current_manuscript/Table_S5.csv) uses the five archived Opus controls and two new GPT-6.3 Astra controls after mapping to the 25-label vocabulary, with equal weight for the two B004 test fields and 63,862 cells evaluated under those labels. The changed-prediction column counts clusters whose assignments differ after mapping, retaining ITLN+ Epithelial and PDPN+ Stromal and treating Noise as outside the vocabulary.

To refit the 16 frozen-development logistic calibrators and compare calibration and risk-coverage hashes, use the [November 11 replay](revision/reviewer47_publication_replay.md) with `--recompute-calibration`. Those summaries use the 32 primary B004 sets, which were complete in that snapshot.

The [current table index](supplementary_table_numbering.md) lists the retained tables and file-only Table S9. [Source Data](../data/source_data/README.md) preserves the displayed values of tables moved out of the manuscript. The [earlier B004 and processing export](tables/ieee_reviewer47_20261119/manifest.json) supports the archived replay. The supervised classifiers use training reference labels. K100/200 coarsening merges existing clusters. Calibration estimates within-donor reference agreement.

## Manuscript artwork and figure generation

The [saved manuscript artwork](../figures/current_manuscript/PNG) uses the current figure numbers. The [figure map](figure_map.md) links current figures to the [stable renderer identifiers and source files](../notebooks/final_figures/README.md). For Figure 4, the [renderer instructions](../figures/current_manuscript/Figure_4_benchmark.md#rendering-the-artwork) describe how to assemble retained artwork and draw the heatmap from released benchmark scores.

To reproduce the archived B004 prompt and marker-representation controls that preceded the current Figures S2 and S8, use a fresh output directory:

```bash
python3.12 scripts/render_reviewer47_figures.py --output outputs/reviewer47_completed_figures
```

The [B004 Leiden Noise-label sensitivity data](../figures/current_manuscript/figure_s12_agreement_changes.csv) report changes by held-out field. The offline command reproduces the earlier scoring and artwork from the [frozen inputs](../data/frozen/b004_astra_noise_20261120/manifest.json).

```bash
python3.12 scripts/render_figure_s15.py --output outputs/Figure_S15.png
```

For the other native figure exports, use the renderer identifiers below:

```bash
python3.12 scripts/render_publication_figures.py --figures 2 3 4 S4 S5 S6 S7 S10 S11
python3.12 scripts/verify_publication_figures.py --figures 2 3 4 S4 S5 S6 S7 S10 S11
```

The renderer checks input hashes before producing 600 dpi PNG/TIFF and editable SVG/native PDF exports. In the legacy exports, panels 2E–H and S7A use the 28-label vocabulary, including Noise, and S6D uses the original non-Noise labels. The Figure 2 scoring bundle contains the numerical replay for the current file-only Table S9. [Figure 2 scoring bundle](../data/frozen/figure2_native28_20261119/README.md)

To synchronize verified changed exports into manuscript artwork and notebook previews, use:

```bash
python3.12 scripts/sync_publication_artwork.py --figures 2 3 4 S4 S5 S6 S7 S10 S11
```

This maintenance command updates the native artwork and notebook previews. The saved Google Docs artwork is published under `figures/current_manuscript`.

## Independent compensation analyses

Figures 1, S3, S4 and S5 use the compensation and matching inputs pinned to [Duke record 565](../configs/duke_record_565_manifest.json). The native renderer reproduces the earlier exports with identifiers `1 S1 S2 S3A S3B S3C`. The current Figure S5B and S5C show Leiden results. [Figure S5 source data and renderer](../figures/current_manuscript/figure_s5_source_data.md)

The current Figure S6A uses the [25-label profiles](hubmap25/profiles.csv) in the [marker order documented in the figure map](figure_map.md). The earlier 27-category profiles can be regenerated from the checksum-matched reference H5AD using `scripts/revision/prepare_reference47_profiles.py`. Its arguments specify the H5AD, exact reference-cell keys, protocol and a fresh output directory. The source uses the stored values for the 45 H5AD X channels and the CD123/CDX2 observation channels. The frozen profile CSV is sufficient for ordinary figure replay.

## Archived entry points

The [publication archive](../data/historical/publication_before_primary47_20261109/index.json) preserves figures, controls, repeatability and table snapshots from earlier revisions. The one-, three- and five-repetition preparation configurations are preserved with the [pre-scoring record](../data/historical/annotation47_pre_scoring_20261110/manifest.json). The completed single-repetition outputs define the current annotation results.

Earlier `render_figure_03_manuscript.py`, `render_figure_04_historical_claude.py` where present, `render_current_tables.py`, `render_figure_s09.py` and revision scripts for means-only replotting and repeated paired decompositions reconstruct archival snapshots. Their labels, vocabularies and model settings can differ from the current study and must not be substituted into active manuscript figures. The same boundary applies to `notebooks/historical_reconstructions`, the prior replay manifest and the unchanged [October 30 release](revision_public_deposition_20261030.md). Archival checksum checks verify preservation, not current scientific results.

The [publication metadata archive](../archive/reviewer47_publication_before_20261111/metadata_index.json) preserves the exact previous Git HEAD records and original financial scope. The artwork archive has its own index. Neither the earlier $77.08 charge record nor its $90 cap represents the enlarged current study; native billing and unresolved attempts remain separately documented in the current execution metadata.
