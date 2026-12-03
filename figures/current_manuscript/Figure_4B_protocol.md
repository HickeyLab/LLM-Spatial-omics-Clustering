# Figure 4B HuBMAP benchmark

The comparison uses 300 frozen Leiden clusters per donor across eight HuBMAP donors and the same 23-label vocabulary for both models. B004 was the development donor. GPT-6.2 Astra reused the marker means, positive fractions, prompts, label dictionary, and cluster assignments from all 42 archived GPT-6.2 Sol request groups. Both runs used maximum reasoning through the native OpenAI Batch API and returned one accepted label for each of the 2,400 clusters.

The Astra run allowed up to 128,000 output tokens per request. The archived Sol caps were 45,000 for 30 requests and 96,000 for 12. All 42 Astra responses passed validation, and the longest used 36,707 output tokens.

Both models were scored on the same 2,046,305 eligible cells across 64 fields. Reference agreement is the fraction of eligible cells with matching labels within each field. Each field has equal weight within a donor, and each donor has equal weight in the overall mean. The cluster-majority upper bound is the highest agreement achievable under those weights with one reference label per frozen cluster.

Astra reached 62.28% equal-donor reference agreement versus 57.11% for Sol, a gain of 5.18 percentage points. Astra improved agreement for all eight donors. The equally weighted cluster-majority upper bound was 76.32%. [Donor scores](Figure_4B_scores.csv)
