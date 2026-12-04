# External cohorts in Figure 4B

[Table S16](Table_S16.csv) records the protocols for the 23 external cohorts shown in Figure 4B. The external block shows Leiden–GPT-6.2 Astra reference agreement, the Leiden cluster-majority upper bound, and six supervised reference-agreement scores for each cohort. The benchmark covers 961,353 eligible query cells and 138 supervised comparisons. The [archived external scores](Figure_4C_scores.csv) are percentages rounded to two decimal places and were carried into the [combined score table](../Figure_4_benchmark_scores.csv).

The [expansion screening record](Figure_4C_external_screen.csv) lists all 14 candidates considered for the four added rows. Four reached the 70% reference-agreement cutoff in the archived screening run, and nine had agreement below it. Meyer TNBC was screened out at its cluster-majority upper bound of 36.82%, so its model agreement is blank.

The archived scNym compatibility checks found that the released workflow expects nonnegative log1p(CPM) values, while the normalized marker matrices contain signed values. The expansion ran the six supervised methods shown in Figure 4B.
