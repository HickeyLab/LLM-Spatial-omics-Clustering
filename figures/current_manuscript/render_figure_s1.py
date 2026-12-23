"""Render the pooled 25-label Leiden–Opus confusion matrices for Figure S1."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from hubmap_plot import ELIGIBLE, HERE, LABELS


def read_counts(path):
    counts = pd.read_csv(path, index_col=0)
    if (
        set(counts.index) != LABELS
        or not counts.index.is_unique
        or list(counts.columns) != [*counts.index, "Noise"]
    ):
        raise ValueError(
            "Expected all 25 reference labels and an extra prediction column for Noise"
        )
    values = counts.to_numpy(float)
    if (
        not np.isfinite(values).all()
        or (values < 0).any()
        or (values % 1 != 0).any()
        or values.sum() != ELIGIBLE
        or (values.sum(axis=1) == 0).any()
    ):
        raise ValueError(
            "Expected integer counts for 63,862 cells with all reference labels represented"
        )
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "counts", type=Path, nargs="?", default=HERE / "figure_s1_confusion_counts.csv"
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="Output PNG pathname"
    )
    args = parser.parse_args()
    from supplement_charts import s1

    s1(args.output, args.counts)


if __name__ == "__main__":
    main()
