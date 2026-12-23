# External cohorts in Figure 4B

[Table S8](Table_S8.csv) records the protocols for the 23 external cohorts shown in Figure 4B. The external block shows Leiden–GPT-6.3 Astra reference agreement, the Leiden cluster-majority upper bound, and six supervised reference-agreement scores for each cohort. The benchmark covers 961,353 query cells evaluated under the Table S8 protocols and 138 supervised comparisons. The [external scores](Figure_4C_scores.csv) are percentages rounded to two decimal places and feed the [combined score table](../Figure_4_benchmark_scores.csv).

### Barrett’s esophagus and tonsil

All six classifiers used the 44 marker values in the [authors’ data release](https://zenodo.org/records/6863872) without additional specimen-wise z-scoring. The release CSV has SHA-256 `3b308d8cb11782cc628fc658a8cb9541643638a5c545a2b5b589639c6d456729`. Each classifier trained on the other specimen using the nine shared native labels. All 45,958 Barrett’s cells and 173,968 tonsil cells were scored. The shared labels covered 30,335 Barrett’s cells and 142,101 tonsil cells, giving closed-set agreement ceilings of 66.01% and 81.68%. The [verification table](barrett_tonsil_released_transfer.csv) gives correct-cell counts, both agreement denominators, and prediction hashes.

The classical runs used XGBoost 3.4.1 and scikit-learn 1.9.1 with seed 20261123. XGBoost used 100 trees, depth 5, learning rate 0.1, and histogram tree construction. The linear SVM fitted its scaler on the labeled training cells. Random forest and AdaBoost each used 100 estimators. Seurat 6.0.1 retained reference scaling, 30 principal components, and anchor transfer. The closed-set STELLAR runs used the [pinned upstream implementation](https://github.com/snap-stanford/stellar/tree/13c81ad41d4db7cc44c3a7d2d6cd5b15c5ad2b2c), native spatial coordinates, an adaptive radius set to the median tenth-neighbor distance, 20 epochs, and seed 1.

### Expansion screening

The [expansion screening record](Figure_4C_external_screen.csv) lists all 14 candidates considered for the four added rows. Four reached the 70% reference-agreement cutoff in the archived screening run, and nine had agreement below it. Meyer TNBC was screened out at its cluster-majority upper bound of 36.82%, so its model agreement is blank.

The archived scNym compatibility checks found that the released workflow expects nonnegative log1p(CPM) values, while the normalized marker matrices contain signed values. The expansion ran the six supervised classifiers shown in Figure 4B.
