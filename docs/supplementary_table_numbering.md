# Current supplementary tables

Table S9 supplies the comparisons under the 28-label vocabulary in two companion files. The [table crosswalk](../configs/supplementary_table_crosswalk.json) records table sources. Tables moved out of the manuscript are available separately as [Source Data](../data/source_data/README.md).

| Display label | Content | Current source |
| --- | --- | --- |
| S1 | REDSEA matching and cell retention | [Table_S1.csv](tables/ieee_reviewer47_20261119/Table_S1.csv) |
| S2 | Frozen clustering configurations and hyperparameters | [Table_S2.csv](tables/current_manuscript/Table_S2.csv), [47-marker clustering manifest](../data/frozen/clustering47_primary_20261108/manifest.json) |
| S3 | Equal-test-region agreement for both input arms and paired change | [Table_S3.csv](tables/current_manuscript/Table_S3.csv) |
| S4 | Requested model identities, transport and inference settings | [Table_S4.csv](tables/current_manuscript/Table_S4.csv), [completed execution records](revision/reviewer47_completed_publication_20261115.md) |
| S5 | Five Opus 5.5 controls and two Astra–Leiden controls scored under the 23-label vocabulary | [Table_S5.csv](tables/current_manuscript/Table_S5.csv) |
| S6 | Conventional B004 annotation classifiers | [Table_S6.csv](tables/current_manuscript/Table_S6.csv) |
| S7 | K100/K200 post-clustering coarsening | [Table_S7.csv](tables/current_manuscript/Table_S7.csv) |
| S8 | Protocols for the 23 external cohorts in Figure 4B | [Table S8](../figures/current_manuscript/external_benchmark/Table_S8.csv) |
| S9 | Twelve conditional clustering comparisons under the 28-label vocabulary | [conditional_comparisons.csv](../data/frozen/figure2_native28_20261119/conditional_comparisons.csv), [96 regional observations](../data/frozen/figure2_native28_20261119/paired_regional_observations.csv) |

Tables S3, S6, and S7 use the same 62,369 cells evaluated under the 23-label vocabulary and give the two B004 test regions equal weight. S3 reports reference agreement after mapping the archived four-model predictions to the 23-label vocabulary. Paired changes are calculated before rounding. S6 reports agreement and fixed-23 macro-F1 after mapping the archived classifier predictions. S7 evaluates the original clusterings and the frozen Ward merges. The earlier 28-label results remain available for [paired agreement](tables/ieee_reviewer47_20261119/Table_S6a.csv), [conventional classifiers](tables/ieee_reviewer47_20261119/Table_S10.csv), and [cluster coarsening](tables/ieee_reviewer47_20261119/Table_S11.csv).

Table S5 uses marker means and positive fractions for the blinded baselines. Reference agreement gives equal weight to the two B004 test regions across 62,369 cells eligible under the 23-label vocabulary. The changed-prediction count compares mapped predictions across all planned clusters, treating Noise, ITLN+ Epithelial, and PDPN+ Stromal predictions as one group. [Earlier 28-label results](tables/ieee_reviewer47_20261119/Table_S9.csv)

Table S9 contains all six method pairs for weighted F1 and cluster purity, with Holm correction across those 12 comparisons. For the results under the 23-label vocabulary in Figure 2E/G and Results Section 3.2, see the [conditional comparisons](tables/current_manuscript/Figure_2_shared23_conditional_comparisons.csv) and [96 paired regional observations](tables/current_manuscript/Figure_2_shared23_paired_regional_observations.csv). The supplementary methods describe the regional sign-exchangeability assumptions and within-donor scope.

Earlier versions of S2B, S6b and S6c are available in the [IEEE archive](tables/ieee/manifest.json) and [November 11 reviewer table snapshot](tables/ieee_reviewer47_20261111/manifest.json). Earlier studies and their reconstruction entry points are available in the [checksum archive](../data/historical/publication_before_primary47_20261109/index.json).

The [B004 and methods archive](tables/ieee_reviewer47_20261119/README.md) retains the earlier editable tables and previews.
