# Source Data from earlier scoring runs

For the current 25-label release, see the [scoring record](../../docs/hubmap25.md), [tables](../../docs/supplementary_table_numbering.md) and [figures](../../docs/figure_map.md).

These CSVs preserve the displayed labels, values, precision and units from the saved manuscript tables. Source Data labels identify files in the earlier snapshot. Former table numbers identify their archived provenance. The original table notes are reproduced below.

| Source Data | Former table | Saved title | Data rows |
| --- | --- | --- | ---: |
| [1a](Table_S8a.csv) | S8a | GPT-6 ASTRA MARKER-REPRESENTATION COMPARISON | 16 |
| [1b](Table_S8b.csv) | S8b | CLAUDE OPUS 5.5 MARKER-REPRESENTATION COMPARISON | 16 |
| [1c](Table_S8c.csv) | S8c | GEMINI 4 ARGON MARKER-REPRESENTATION COMPARISON | 16 |
| [1d](Table_S8d.csv) | S8d | DEEPSEEK V4.1 FLASH 1017 MARKER-REPRESENTATION COMPARISON | 16 |
| [2a](Table_S12a.csv) | S12a | GPT-6 ASTRA CALIBRATION OF REFERENCE-AGREEMENT ESTIMATES | 12 |
| [2b](Table_S12b.csv) | S12b | CLAUDE OPUS 5.5 CALIBRATION OF REFERENCE-AGREEMENT ESTIMATES | 12 |
| [2c](Table_S12c.csv) | S12c | GEMINI 4 ARGON CALIBRATION OF REFERENCE-AGREEMENT ESTIMATES | 12 |
| [2d](Table_S12d.csv) | S12d | DEEPSEEK V4.1 FLASH 1017 CALIBRATION OF REFERENCE-AGREEMENT ESTIMATES | 12 |

[Manifest](manifest.json) records the checksums and former labels. The five transfer files formerly labeled S13a–b, S15a–b and S18 are archived.

## Original notes

### Source Data 1a–d

Means are transformed and standardized cluster-level marker-expression means. Positive fractions are the per-marker proportions of cells with positive processed expression. Reference agreement and fixed-23-label macro-F1 give equal weight to the two B004 test fields. All conditions use the same 62,369 eligible cells and one accepted annotation per cluster.

### Source Data 2a–d

The shared-23 evaluation uses the frozen disjoint field and cluster split and gives the two test fields equal weight. Raw agreement divides matching projected votes by four. Assignments outside the shared vocabulary receive zero raw support and remain errors. Lower Brier score, log loss, and expected calibration error (ECE) indicate better performance.
