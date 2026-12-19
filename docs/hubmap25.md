# HuBMAP annotation with 25 labels

GPT-6.3 Astra achieved **63.48%** mean reference agreement across eight donors. The cluster-majority upper bound was 74.94%. Across the seven donors held out of supervised training, Astra averaged 63.78% and Seurat 74.19%. The [benchmark table](../figures/current_manuscript/Figure_4_benchmark_scores.csv) retains all 23 external cohorts under their original protocols.

## Which labels change?

Start with the 28 HuBMAP reference categories. Exclude only cells labeled Noise. Combine CD36 high Endothelial and CD36 low Endothelial as Endothelial, and combine CD49a+ Smooth muscle and Smooth muscle as Smooth muscle. The resulting 25 labels preserve **ITLN+ Epithelial** and **PDPN+ Stromal** as separate categories. These names retain the source annotations without assuming a more specific cell identity.

The analysis uses the [existing crosswalk](../data/frozen/donor47_results_20261114/scientific_inputs/protocol.json) for the other 23 labels. The same mapping applies to reference labels and saved predictions. M1 macrophages, M2 macrophages and NK cells remain distinct.

| Reference population | 23 labels | ITLN+ Epithelial added | PDPN+ Stromal added | 25 labels |
| --- | ---: | ---: | ---: | ---: |
| B004 test regions | 62,369 | 824 | 669 | 63,862 |
| All B004 regions | 203,220 | 3,664 | 2,703 | 209,587 |
| Eight HuBMAP donors | 2,046,305 | 24,540 | 32,818 | 2,103,663 |

The populations overlap. Counts use the original reference labels before filtering predictions. Across the eight donors, 54,492 of the 2,158,155 cells have the reference label Noise. Both restored categories occur in all 64 regions.

## Reproduce the results offline

Run these commands from the repository root with Python 3.12. The first two use the standard library. The B004 analyses also require NumPy, pandas, SciPy and scikit-learn. The compensation replay requires h5py and the before/after Leiden H5ADs plus the reference H5AD with area measurements.

```sh
python3 scripts/verify_hubmap25.py
python3 scripts/preview_hubmap25.py > comparison.csv
python3 scripts/rescore_b004.py results/b004
python3 scripts/hubmap25_tables.py results/b004 results/tables
python3 scripts/rescore_compensation.py /path/to/h5ads results/compensation
```

The [standard-library replay](../scripts/verify_hubmap25.py) uses [aggregate reference counts](hubmap25/cluster_reference_counts.csv.gz), [Ward merges](hubmap25/ward.csv), [label mappings](hubmap25/labels.json) and [cluster predictions](hubmap25/astra_clusters.csv). It verifies regional scores, the weighted bound, the vocabulary comparison, the cluster-count sweep, repeatability and all [supervised field scores](hubmap25/supervised_fields.csv). The [supervised protocol](../figures/current_manuscript/hubmap_benchmark/README.md) describes the training directions. Raw measurements, provider receipts and private credentials are not distributed here.

## New annotations

The [prompt](hubmap25/prompt.json) supplied 47 standardized marker means rounded to thousandths, without positive fractions, examples, tissue locations, model tools or reference assignments. Case numbers restart within each [request group](hubmap25/groups.csv). The [execution record](hubmap25/execution.json) and [request ledger](hubmap25/requests.csv) cover 297 accepted groups with 16,440 assignments. Seventeen attempts ended at the provider credit limit and two responses reached the output limit. We retried only those 19 incomplete groups. The three direct runs at K=300 used identical inputs and separate responses. For the 28-choice comparison we changed the label list and corresponding allowed codes.

- Figure 4 uses the first K=300 run. [Field scores](hubmap25/astra_fields.csv) and [donor scores](hubmap25/astra_donors.csv) give equal weight to regions within donors and to donors in the overall mean.
- [Figure S9](hubmap25/Figure_S9.csv) compares native scoring (48.52%), mapping the same 28-choice predictions and references to 25 labels (56.99%), and direct prediction with 25 choices (63.48%). Scoring uses the same eligible cells in all three arms.
- [Figure S11](hubmap25/summary.csv) uses one run at each K of 30, 50, 75, 100, 150, 200, 250 and 300. Smaller partitions merge the original Leiden groups by cell-count-weighted Ward clustering of full-precision profiles. The highest agreement was 64.51% at K=150. Macro-F1 averages all 25 classes within each region, assigning zero when a class is absent. [Rare-label recall](hubmap25/sweep_recall.csv) averages pooled recalls of the five labels each representing less than 1% of eligible cells.
- [Figure S12](hubmap25/consistency.csv) compares all three runs. Equal-donor agreement was 63.48%, 63.77%, and 64.01%. All three assigned the same label to 2,219 clusters (92.5%).

## Archived B004 predictions and controls

Original B004 prompts offered 28 labels. The [B004 analyses](hubmap25/b004) rescore saved assignments. Figures 3 and S7 use the [December 2 DeepSeek rerun](hubmap25/DeepSeek_20261202.csv). Figure S8 and Table S3 use the original DeepSeek predictions. Figures 3 and S8 retain cells where both labels map. Figure S7 and Tables S3, S5 and S6 include all 63,862 eligible test cells and count unmapped labels as errors. Under the latter rule, agreement increased in eight of 16 comparisons after adding positive fractions. Among retained cells it increased in nine.

The [Opus sensitivity test](tables/current_manuscript/opus_method_name_regions.csv) averages the four paired method differences within each test region. The mean difference with the method name was −3.85 percentage points. The two-sided sign-flip test gave p = 0.50 across four sign assignments. Two regions cannot establish equivalence. The separate [clustering tests](tables/current_manuscript/Figure_2_paired_tests.csv) use all eight regions and adjust across 12 comparisons.

For [compensation](hubmap25/compensation), Figure 1C uses directed matches within 15 units. Figures 1D–F compare regional estimates at 10 units. Figure S5B–C requires the same segmented object and matched reference in both conditions. The [figure index](figure_map.md) and [table index](supplementary_table_numbering.md) give the current display order. The [previous release](https://github.com/HickeyLab/LLM-Spatial-omics-Clustering/tree/7a3e833) preserves the 23-label results.
