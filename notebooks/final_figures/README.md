# Manuscript figure notebooks and replay

The [current figure map](../../docs/figure_map.md) lists the saved manuscript's display numbers, artwork, and links to relevant replay sources. The [display crosswalk](../../configs/manuscript_display_crosswalk.json) pins artwork hashes and links to the [current captions](../../figures/current_manuscript/Figure_captions.txt).

## Archived native replay

These notebooks use stable native figure identifiers and reproduce frozen source snapshots. The notebooks historically associated with displayed Figures S2 and S10 replay the November 11 snapshot. The [completed B004 renderer](../../scripts/render_reviewer47_figures.py) replays the later completed result bank.

- [Completed B004 offline replay](../../docs/revision/reviewer47_completed_publication_20261115.md) verifies the recovered DeepSeek result, the completed Astra controls and the earlier frozen results.
- [Cross-donor offline replay](../../docs/manuscript_reproduction.md#completed-cross-donor-scoring) verifies the donor panel inputs and tables.
- [Archived supplementary table index](../../docs/supplementary_table_numbering.md) lists the original table exports and their sources.
- [Supplementary Note 1](supplementary_note_01_llm_cluster_annotation.ipynb) displays a frozen 47-marker Leiden–Opus request and its accepted final response. It verifies source hashes before display.
