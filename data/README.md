# Data access

Use the [manuscript figure map](../docs/figure_map.md) and [table index](../docs/supplementary_table_numbering.md) to find the data for a specific result. The files in Git include deposited tables, plotted values, and frozen replay inputs. Large cell-level measurements are available through the records below.

| Resource | Contents | Access |
| --- | --- | --- |
| [Current figures and captions](../docs/figure_map.md) | Current artwork, source values where supplied, and versioned rendering or replay entry points | In this repository |
| [Source Data](source_data/README.md) | Displayed values from tables that moved out of the manuscript | In this repository |
| [Figure 4B benchmark scores](../figures/current_manuscript/Figure_4_benchmark.md) | Combined HuBMAP and external cohort scores and the evaluation protocols | In this repository |
| [Primary B004 cluster assignments](frozen/clustering47_primary_20261108/README.md) and [annotation bank](frozen/annotation47_results_20261111/README.md) | Frozen memberships, saved responses, and scores for the 47-marker benchmark | In this repository |
| [Reviewer replay inputs](../docs/manuscript_reproduction.md#reviewer-controls-and-recalibration-replay) | Saved B004 annotation results and reviewer experiments | In this repository. The offline replay needs no API key or H5AD file. |
| [Duke Research Data Repository record 505](https://research.repository.duke.edu/record/505) | `CODEX_annotated.zip`, containing `20260130_HuBMAP_experted_annotated.h5ad` | External download. The loader checks the archive MD5 and extracted H5AD SHA-256. |
| [Duke Research Data Repository record 565](https://research.repository.duke.edu/record/565) | Twelve before/after REDSEA H5ADs and the historical Yang reference H5AD | External download. Version 1, DOI [10.7924/r4r565](https://doi.org/10.7924/r4r565). See the [file manifest](../configs/duke_record_565_manifest.json). |

## External measurements

Record 505 supplies an annotated H5AD for the Figure 2 reference workflow and related downstream analyses. The loader caches the ZIP, extracted H5AD, and verification receipt under the ignored `data/raw/duke_research_repository/` directory.

Record 565 supplies the compensation and matching inputs for current Figures 1 and S3–S5. For the corresponding figure notebooks, download the exact files into `data/processed/`. Use the [record 565 manifest](../configs/duke_record_565_manifest.json) to check filenames, sizes, and MD5 values. The Figure 1 reference-matching step uses `20260130_HuBMAP_Yang_annotate_with_area.h5ad` from record 565. Treat the record 505 reference H5AD as a separate input.

## Frozen and historical inputs

- The [primary clustering manifest](frozen/clustering47_primary_20261108/manifest.json) pins the current 47-marker B004 benchmark partitions. The [earlier K=300 bundle](frozen/v3_k300_assignments/README.md) contains separate byte-preserved assignments and modal labels for the earlier Figure 2 export.
- The [frozen data guide](frozen/README.md) and [historical publication archive](historical/publication_before_primary47_20261109/index.json) link prior figures, scores, and manifests. The [legacy table guide](tables/README.md) describes the archived Table S2 data.

Store immutable source measurements under `data/raw/`, temporary transformations under `data/interim/`, and notebook-ready measurements under `data/processed/`. These data files are local to your checkout. Record the source, version, and transformation history when preparing inputs.
