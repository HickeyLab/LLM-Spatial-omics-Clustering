# Current supplementary tables

Table S7 supplies the original 28-label comparisons in two companion files. The [table crosswalk](../configs/supplementary_table_crosswalk.json) records the reviewer and donor replay sources. Tables moved out of the manuscript are available separately as [Source Data](../data/source_data/README.md).

| Display label | Content | Current source |
| --- | --- | --- |
| S1 | REDSEA matching and cell retention | [Table_S1.csv](tables/ieee_reviewer47_20261119/Table_S1.csv) |
| S2A | Frozen clustering configurations and hyperparameters | [Table_S2A.csv](tables/ieee_reviewer47_20261119/Table_S2A.csv), [47-marker clustering manifest](../data/frozen/clustering47_primary_20261108/manifest.json) |
| S6a | Equal-test-region agreement for both input arms and paired change | [Table_S6a.csv](tables/current_manuscript/Table_S6a.csv) |
| S6d | Requested model identities, transport and inference settings | [Table_S6d.csv](tables/ieee_reviewer47_20261119/Table_S6d.csv), [completed execution records](revision/reviewer47_completed_publication_20261115.md) |
| S7 | Twelve conditional clustering comparisons under the original 28-label vocabulary | [conditional_comparisons.csv](../data/frozen/figure2_native28_20261119/conditional_comparisons.csv), [96 regional observations](../data/frozen/figure2_native28_20261119/paired_regional_observations.csv) |
| S9 | Five Opus 5.5 controls and two Astra–Leiden controls scored against the shared 23 labels | [Table_S9.csv](tables/current_manuscript/Table_S9.csv) |
| S10 | Conventional B004 annotation classifiers | [Table_S10.csv](tables/current_manuscript/Table_S10.csv) |
| S11 | K100/K200 post-clustering coarsening | [Table_S11.csv](tables/current_manuscript/Table_S11.csv) |
| S16 | Protocols for the 23 external cohorts in Figure 4B | [Table S16](../figures/current_manuscript/external_benchmark/Table_S16.csv) |

Tables S6a, S10, and S11 use the same 62,369 cells evaluated under the shared 23-label vocabulary and give the two B004 test fields equal weight. S6a reports reference agreement after mapping the archived four-model predictions to the shared 23-label vocabulary. Paired changes are calculated before rounding. S10 reports agreement and fixed-23 macro-F1 after mapping the archived classifier assignments. S11 evaluates the original clusterings and the frozen Ward merges. The earlier 28-label results remain available for [S6a](tables/ieee_reviewer47_20261119/Table_S6a.csv), [S10](tables/ieee_reviewer47_20261119/Table_S10.csv), and [S11](tables/ieee_reviewer47_20261119/Table_S11.csv).

Table S9 uses marker means and positive fractions for the blinded baselines. Reference agreement gives equal weight to the two B004 test fields across 62,369 cells eligible under the shared 23-label vocabulary. Changed projected assignments compare paired shared labels across all planned clusters, grouping assignments outside the vocabulary together for this count. [Earlier 28-label results](tables/ieee_reviewer47_20261119/Table_S9.csv)

S7 contains all six method pairs for weighted F1 and cluster purity, with Holm correction across those 12 comparisons. For the shared 23-label results in Figure 2E/G and Results Section 3.2, see the [conditional comparisons](tables/current_manuscript/Figure_2_shared23_conditional_comparisons.csv) and [96 paired regional observations](tables/current_manuscript/Figure_2_shared23_paired_regional_observations.csv). The supplementary methods describe the regional sign-exchangeability assumptions and within-donor scope. [GitHub manuscript](manuscript_primary47.md)

Earlier versions of S2B, S6b and S6c are available in the [IEEE archive](tables/ieee/manifest.json) and [November 11 reviewer table snapshot](tables/ieee_reviewer47_20261111/manifest.json). Earlier studies and their reconstruction entry points are available in the [checksum archive](../data/historical/publication_before_primary47_20261109/index.json).

The [B004 and methods archive](tables/ieee_reviewer47_20261119/README.md) and [B005/B006 archive](tables/ieee_donor47_20261116/manifest.json) retain the earlier editable tables and previews, including [the SpatialSort random-seed comparison (S14b)](tables/ieee_donor47_20261116/Table_S14b.csv).
