# External cohorts in Figure 4B

[Table S8](Table_S8.csv) records the protocols for the 23 external cohorts shown in Figure 4B. The external block shows Leiden–GPT-6.3 Astra reference agreement, the Leiden cluster-majority upper bound, and six supervised reference-agreement scores for each cohort. The benchmark covers 961,353 query cells evaluated under the Table S8 protocols and 138 supervised comparisons. The [external scores](Figure_4C_scores.csv) are percentages rounded to two decimal places and feed the [combined score table](../Figure_4_benchmark_scores.csv).

### Barrett’s esophagus and tonsil

All six classifiers used the 44 marker values in the [authors’ data release](https://zenodo.org/records/6863872) without additional specimen-wise z-scoring. The release CSV has SHA-256 `3b308d8cb11782cc628fc658a8cb9541643638a5c545a2b5b589639c6d456729`. Each classifier trained on the other specimen using the nine shared native labels. All 45,958 Barrett’s cells and 173,968 tonsil cells were scored. The shared labels covered 30,335 Barrett’s cells and 142,101 tonsil cells, giving closed-set agreement ceilings of 66.01% and 81.68%. The [verification table](barrett_tonsil_released_transfer.csv) gives correct-cell counts, both agreement denominators, and prediction hashes.

The classical runs used XGBoost 3.4.1 and scikit-learn 1.9.1 with seed 20261123. XGBoost used 100 trees, depth 5, learning rate 0.1, and histogram tree construction. The linear SVM fitted its scaler on the labeled training cells. Random forest and AdaBoost each used 100 estimators. Seurat 6.0.1 retained reference scaling, 30 principal components, and anchor transfer. The closed-set STELLAR runs used the [pinned upstream implementation](https://github.com/snap-stanford/stellar/tree/13c81ad41d4db7cc44c3a7d2d6cd5b15c5ad2b2c), native spatial coordinates, an adaptive radius set to the median tenth-neighbor distance, 20 epochs, and seed 1.

### Nine-label sensitivity analysis

Figure 4B retains the all-cell comparison. Astra could choose among 12 labels for Barrett’s esophagus and 10 for tonsil. The [Table S8 sensitivity analysis](Table_S8_shared_labels.csv) restricts both predictions and reference labels to the intersection of those vocabularies. It has no effect on the 23-cohort mean.

We repeated Astra inference on all 32 frozen Leiden clusters in each specimen. Each request used the original order, counts, 44 marker means per cluster, instructions, output schema and maximum reasoning setting. Only the list of allowed labels changed in the request body. We used synchronous OpenAI Responses requests for this analysis and Batch for the primary comparison. Each response supplied exactly one permitted label for every cluster. The [protocol](shared_label_protocol.json) records vocabulary, transport, request and response hashes, and token counts.

We retained the six classifiers’ original predictions. Since each classifier could already predict only shared labels, removing cells with other reference labels left its number of correct assignments unchanged. We pooled cells within each specimen and scored all methods on the same 30,335 Barrett’s and 142,101 tonsil cells. This comparison changes both the eligible cells and the choices available to Astra, so it cannot isolate the effect of the prompt vocabulary.

To replay the comparison offline, run `python figures/current_manuscript/external_benchmark/score_shared_labels.py`. The script uses [aggregate reference counts and both Astra assignments](shared_label_counts.csv) and the supervised verification table. It also checks the primary all-cell scores against Figure 4B.

### Classifier compatibility

The archived scNym compatibility checks found that the released workflow expects nonnegative log1p(CPM) values, while the normalized marker matrices contain signed values. Figure 4B reports results for the six supervised classifiers listed above.
