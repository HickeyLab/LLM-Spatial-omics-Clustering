# HuBMAP annotation with 25 labels

GPT-6.3 Astra achieved **63.48%** mean reference agreement across eight donors. The cluster-majority upper bound was 74.94%. Across the seven additional HuBMAP donors, Astra averaged 63.78% and Seurat 74.19%. The [benchmark table](../figures/current_manuscript/Figure_4_benchmark_scores.csv) retains all 23 external cohorts under their original protocols.

## How the 28 reference categories map to 25 labels

We selected Leiden–Astra on B004 and compared four marker representations across all eight donors before choosing the means of all 47 markers for Figure 4B. The seven additional donors were independent of supervised training for this comparison but contributed to marker representation selection.

We excluded cells labeled Noise, combined CD36 high Endothelial and CD36 low Endothelial as Endothelial, and combined CD49a+ Smooth muscle and Smooth muscle as Smooth muscle. These groupings evaluate broader cell types and no longer distinguish the CD36 and CD49a subtypes. [Figure S9](hubmap25/Figure_S9.csv) compares the 28-label and 25-label vocabularies across the same eight donors. The [crosswalk](hubmap25/labels.json) applies to both reference labels and 28-label predictions. It keeps M1 macrophages, M2 macrophages and NK cells distinct and retains ITLN+ Epithelial and PDPN+ Stromal as separate categories.

| Reference population | Eligible cells | ITLN+ Epithelial | PDPN+ Stromal |
| --- | ---: | ---: | ---: |
| B004 test regions | 63,862 | 824 | 669 |
| All B004 regions | 209,587 | 3,664 | 2,703 |
| Eight HuBMAP donors | 2,103,663 | 24,540 | 32,818 |

The [B004 counts](hubmap25/b004/reference_counts.csv) are included in the eight-donor totals. The last two columns count cells within each eligible population before filtering predictions. Across the eight donors, 54,492 of the 2,158,155 cells had the reference label Noise. Both ITLN+ Epithelial and PDPN+ Stromal occurred in all 64 regions.

## Reproduce the results offline

Run these commands from the repository root with Python 3.12. The verification script uses only the standard library. The B004 analyses also require NumPy, pandas, SciPy and scikit-learn. The compensation replay requires h5py and the before/after Leiden H5ADs plus the reference H5AD with area measurements.

```sh
python3 scripts/verify_hubmap25.py
python3 scripts/b004_direct25.py results/direct25
python3 scripts/rescore_b004.py results/b004
python3 scripts/hubmap25_tables.py results/b004 results/tables
python3 scripts/b004_figure_tables.py results/b004/25 results/figure_tables
python3 scripts/rescore_compensation.py /path/to/h5ads results/compensation
```

The [direct 25-label replay](hubmap25/b004/direct25) generates the current annotation results in `results/direct25/`. The [historical table builder](../scripts/b004_figure_tables.py) reproduces the [earlier display](hubmap25/b004/historical_display) from the 28-choice calls scored with 25 labels.

For the original clustering results use `results/b004/25/` and `results/tables/25/`. In the compensation CSVs, select rows with `n = 25`.

The [standard-library replay](../scripts/verify_hubmap25.py) uses [aggregate reference counts](hubmap25/cluster_reference_counts.csv.gz), [Ward merges](hubmap25/ward.csv), [label mappings](hubmap25/labels.json) and [cluster predictions](hubmap25/astra_clusters.csv). It verifies regional scores, the weighted bound, the vocabulary comparison, the cluster-count sweep, repeatability and all [supervised field scores](hubmap25/supervised_fields.csv). The [supervised protocol](../figures/current_manuscript/hubmap_benchmark/README.md) describes the training directions. Raw measurements, provider receipts and private credentials are not distributed here.

## New annotations

The [prompt](hubmap25/prompt.json) supplied 47 standardized marker means rounded to thousandths, without positive fractions, examples, tissue locations, model tools or reference assignments. Case numbers restart within each [request group](hubmap25/groups.csv). The [execution record](hubmap25/execution.json) and [request ledger](hubmap25/requests.csv) cover 297 accepted groups with 16,440 assignments. Seventeen attempts ended at the provider credit limit and two responses reached the output limit. We retried only those 19 incomplete groups. The three direct runs at K=300 used identical inputs and separate responses. For the 28-choice comparison we changed the label list and corresponding allowed codes.

- Figure 4 uses the first K=300 run. [Field scores](hubmap25/astra_fields.csv) and [donor scores](hubmap25/astra_donors.csv) give equal weight to regions within donors and to donors in the overall mean.
- [Figure S9](hubmap25/Figure_S9.csv) compares native scoring (48.52%), mapping the same 28-choice predictions and references to 25 labels (56.99%), and direct prediction with 25 choices (63.48%). Scoring uses the same eligible cells in all three arms.
- [Figure S11](hubmap25/summary.csv) uses one run at each K of 30, 50, 75, 100, 150, 200, 250 and 300. Smaller partitions merge the original Leiden groups by cell-count-weighted Ward clustering of full-precision profiles. The highest agreement was 64.51% at K=150. Macro-F1 averages all 25 classes within each region, assigning zero when a class is absent. [Rare-label recall](hubmap25/sweep_recall.csv) averages pooled recalls of the five labels each representing less than 1% of eligible cells.
- [Figure S12](hubmap25/consistency.csv) compares all three runs. Equal-donor agreement was 63.48%, 63.77%, and 64.01%. All three assigned the same label to 2,219 clusters (92.5%).

## B004 predictions and controls

The [direct 25-label assignments](hubmap25/b004/direct25/assignments.csv) cover four LLMs, four clustering methods and four marker representations plus seven matched controls. The earlier [Astra rerun](hubmap25/b004/astra63) used 28 choices. Changes in models and inference settings prevent attributing score differences to vocabulary alone.

All comparisons use the same 63,862 eligible cells. With marker means and positive fractions, Leiden–Helium led in reference agreement (62.95%) and Leiden–Astra led in macro-F1 (0.4880). The pipeline for Figure 4 was selected in the initial B004 comparison. Figure 4 uses means alone.

[Figure S8](../figures/current_manuscript/figure_s8_scores.csv) weights the transverse colon and mid-jejunum equally. Adding positive fractions increased agreement in nine of the 16 comparisons. Table S6 scores the [archived classifiers](hubmap25/b004/direct25/classifier_regions.csv) without refitting. Predicted Noise counts as a disagreement and a miss for the true class.

The [raw cutoffs](../figures/current_manuscript/figure_s2_coverage.csv) use all eligible cells. The [calibration analysis](hubmap25/b004/direct25/calibration.csv) compares raw votes, a logistic fit and a constant on a common held-out set per method. Its development and evaluation sets share neither regions nor cluster IDs.

The [Opus sensitivity test](tables/current_manuscript/opus_method_name_regions.csv) averages the four paired method differences within each test region. The mean difference with the method name was +0.12 percentage points. The two-sided sign-flip test gave p = 1.00 across four sign assignments. Two regions cannot establish equivalence. The separate [clustering tests](tables/current_manuscript/Figure_2_paired_tests.csv) use all eight regions and adjust across 12 comparisons.

For [compensation](hubmap25/compensation), Figure 1C uses directed matches within 15 units. Figures 1D–F compare regional estimates at 10 units. Figure S5B–C requires the same segmented object and matched reference in both conditions. The [figure index](figure_map.md) and [table index](supplementary_table_numbering.md) give the current display order.
