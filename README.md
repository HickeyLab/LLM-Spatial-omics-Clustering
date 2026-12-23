# Evaluation of Clustering Methods and Large Language Models for Spatial Proteomic Cell Type Annotation

This repository accompanies the Hickey Lab study of cell type annotation in spatial proteomics. The study compares unsupervised clustering methods, tests how large language models label clusters using marker representations, and evaluates the resulting labels against expert references. The manuscript evidence includes the B004 benchmark, HuBMAP donor transfer, and 23 external cohorts.

- **[Replay the B004 benchmark](#replay-the-b004-benchmark)** to reproduce scores from saved 28-label results and write `verification.json`.
- **[Annotate your clusters](docs/annotation.md)** to preview a run locally from a CSV of marker representations or clustered AnnData, then submit it to populate `annotations.csv` with labels and statuses.

[Reproduce the 25-label HuBMAP results](docs/hubmap25.md) for 2,103,663 eligible cells across eight donors. The [GPT-6.3 Astra rerun](docs/hubmap25/b004/astra63) uses the 28-label B004 prompts and 25-label scoring for Figures 3, S2, S7 and S8 and Tables S3–S4. The earlier 28-label replay remains available below.

[Figure map](docs/figure_map.md) · [Source Data](data/source_data/README.md) · [Data access](data/README.md)

<picture>
  <source media="(max-width: 520px)" srcset="docs/assets/study-workflow-mobile.svg">
  <img src="docs/assets/study-workflow.svg" alt="Group cells, summarize markers, and assign cell types.">
</picture>

<a name="reproduce-the-study"></a>

## Replay the B004 benchmark

Start with the **offline B004 reviewer replay**. It reads saved model responses and regenerates benchmark scores using the 28-label vocabulary. Use Python 3.12 from the repository root. The replay needs neither an API key nor a raw H5AD file.

```bash
git clone --depth 1 https://github.com/HickeyLab/LLM-Spatial-omics-Clustering.git
cd LLM-Spatial-omics-Clustering
python3.12 -m venv .venv-replay
source .venv-replay/bin/activate
python -m pip install -r requirements-reviewer47.txt
python -B scripts/replay_completed_reviewer47.py --output outputs/manuscript_replay/reviewer47_completed_replay
```

Use a fresh output directory. The new `verification.json` should record **71 completed sets**, **284 accepted logical requests**, and **20,076 cluster predictions**. The [reproduction guide](docs/manuscript_reproduction.md) explains how this replay relates to the current 25-label results. The [environment guide](docs/environments.md) maps each workflow to its dependencies.

<a name="annotate-your-dataset"></a>

## Annotate your clusters

Use the [annotation quickstart](docs/annotation.md) to label existing clusters from a CSV of marker representations or clustered AnnData. Install the command from a versioned checkout, then prepare and inspect a run locally. Submit it to the OpenAI Responses API when ready. The [paired synthetic example](examples/annotation/) shows how both formats produce the same marker representations.

## Current manuscript figures

| What you need | Where to find it |
| --- | --- |
| Current figures and captions | [Figure map](docs/figure_map.md) · [Artwork](figures/current_manuscript/PNG) · [Captions](figures/current_manuscript/Figure_captions.txt) · [Artwork manifest](figures/current_manuscript/Figure_manifest.json) |
| Supplementary tables and plotted values | [Table index](docs/supplementary_table_numbering.md) · [Source Data](data/source_data/README.md) |
| HuBMAP and external cohort benchmark | [Complete Figure 4](figures/current_manuscript/Figure_4_Complete.png) · [Benchmark protocols and scores](figures/current_manuscript/Figure_4_benchmark.md) |
| Annotated measurements and compensation inputs | [Data access guide](data/README.md) |

## Repository guide

| Location | Contents |
| --- | --- |
| [`docs/`](docs) · [`configs/`](configs) | Study guides, protocol records, and manifests |
| [`notebooks/`](notebooks) · [`scripts/`](scripts) | Figure notebooks, renderers, and offline replay commands |
| [`src/`](src) · [`tests/`](tests) | Public annotation command, shared Python analysis code, and validation checks |
| [`examples/annotation/`](examples/annotation) | Worked input for the CSV and clustered AnnData workflows |
| [`figures/`](figures) · [`data/`](data) · [`outputs/`](outputs) | Saved artwork, deposited source values, frozen inputs, and published output records |

## Archived replay snapshot

The [November B004 snapshot](docs/archive/b004_replay_snapshot.md) preserves the original result scope and figure and table numbering.

- <a name="figure-reproduction"></a> [Figure reproduction](docs/archive/b004_replay_snapshot.md#figure-reproduction) and native exports
- <a name="annotation-results-and-scoring"></a> [Annotation results and scoring](docs/archive/b004_replay_snapshot.md#annotation-results-and-scoring)
- <a name="reviewer-experiments"></a> [Reviewer experiment records](docs/archive/b004_replay_snapshot.md#reviewer-experiments)
- <a name="tables-and-offline-reproduction"></a> [Tables and offline reproduction](docs/archive/b004_replay_snapshot.md#tables-and-offline-reproduction)

## Archived evidence

The [checksum-indexed publication archive](data/historical/publication_before_primary47_20261109/index.json), [experiment registry](configs/experiment_registry.json), and [October 30 revision release](https://github.com/HickeyLab/LLM-Spatial-omics-Clustering/releases/tag/revision-2026-10-30-v1) record earlier versions. When referencing the repository, include the release or commit used. The [data access guide](data/README.md) links the dataset deposits.
