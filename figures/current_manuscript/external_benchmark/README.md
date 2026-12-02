# External benchmark behind Figure 4C

[Table S16](Table_S16.csv) records the protocols for the 23 cohorts shown in Figure 4C. [Table S19](Table_S19.csv) gives Leiden–GPT reference agreement, the Leiden cluster-majority upper bound, and six supervised reference-agreement scores for each cohort. The benchmark covers 961,353 eligible query cells and 138 supervised comparisons.

The [expansion screening record](Figure_4C_external_screen.csv) lists all 14 candidates considered for the four added rows. Four reached the 70% Leiden–GPT reference-agreement threshold, and nine measured below it. Meyer TNBC was screened out at its cluster-majority upper bound of 36.82%, so its model agreement is blank.

The archived scNym compatibility checks found that the released workflow expects nonnegative log1p(CPM) values, while the normalized marker matrices contain signed values. The expansion ran the six supervised methods shown in Figure 4C.
