# Figure 4B HuBMAP benchmark

GPT-6.3 Astra chose among 25 labels using standardized means of 47 markers, maximum reasoning and the OpenAI Batch API. Each of the 42 request groups in the primary run contained 50 or 75 profiles. The [request ledger](../../docs/hubmap25/requests.csv) lists output limits and acceptance by group.

The first of three independent K=300 runs supplies Figure 4, the direct 25-label arm of Figure S9 and the K=300 point in Figure S11. Accuracy was not used to choose the run. The 64 fields include 2,103,663 cells after excluding reference Noise. We averaged within-field agreement equally over eight fields per donor and then equally across donors. The [donor table](Figure_4B_scores.csv) gives 63.48% mean agreement and a 74.94% upper bound. For the bound, the label assigned to each cluster maximizes its contribution to this same weighted score.

See the [comparison with supervised classifiers](Figure_4_benchmark.md) and the [offline scoring instructions](../../docs/hubmap25.md).
