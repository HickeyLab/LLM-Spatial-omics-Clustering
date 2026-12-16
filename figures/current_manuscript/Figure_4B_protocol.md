# Figure 4B HuBMAP benchmark

Figure 4B shows GPT-6.3 Astra reference agreement across eight HuBMAP donors using 300 frozen Leiden clusters per donor and the HuBMAP reference mapped to the 23-label vocabulary. B004 was the development donor. The 42 request groups used all 47 archived marker means, cluster assignments, and prompts listing the labels the model could assign. The run used maximum reasoning through the native OpenAI Batch API and returned one accepted label for each of the 2,400 clusters. The [combined benchmark record](Figure_4_benchmark.md) describes the supervised comparisons.

The Astra run allowed up to 128,000 output tokens per request. One empty response was retried with the same input. All 42 accepted responses passed validation, and the longest used 51,583 output tokens.

Across 64 fields, we scored Astra predictions for 2,046,305 cells whose reference labels mapped to the 23-label vocabulary. Within each field, reference agreement is the fraction of those cells whose predicted label matches the mapped reference label. Each field has equal weight within a donor, and each donor has equal weight in the overall mean. The cluster-majority upper bound is the highest agreement achievable under those weights with one reference label per frozen cluster.

Astra reached 65.02% equal-donor reference agreement, with an equally weighted cluster-majority upper bound of 76.32%. The [donor scores](Figure_4B_scores.csv) give the agreement and upper bound for each donor.
