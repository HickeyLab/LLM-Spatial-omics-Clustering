"""Draw Figure S5 from matching rates and paired Leiden compensation results."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from hubmap_plot import HERE, LABELS

METHODS = ["CellSAM", "Mesmer", "InstanSeg", "CellposeCyto3", "CellposeSAM", "MicroSAM"]


def load_panels(args):
    regions = pd.read_csv(args.regions).pivot(
        index="region", columns="method", values="mean"
    )
    intervals = pd.read_csv(args.intervals).set_index("method")
    scores = pd.read_csv(args.cell_types)
    types = scores.pivot(index="label", columns="method", values="mean")
    if (
        not intervals.index.is_unique
        or len(regions) != 8
        or set(types.index) != LABELS
        or any(
            set(cols) != set(METHODS)
            for cols in [regions.columns, intervals.index, types.columns]
        )
        or not scores["size"].between(1, 8).all()
        or not intervals["n"].eq(25).all()
    ):
        raise ValueError(
            "Expected six methods, eight paired regions and 25 reference labels"
        )
    if not all(np.isfinite(t.to_numpy()).all() for t in [regions, intervals, types]):
        raise ValueError("Missing or invalid compensation scores")
    if not np.allclose(
        regions.mean(), intervals.loc[regions.columns, "mean"], rtol=0, atol=1e-10
    ):
        raise ValueError(
            "Regional averages differ from the supplied bootstrap summaries"
        )
    return regions[METHODS], intervals, types[METHODS]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--regions", type=Path, default=HERE / "figure_s5_regional_f1_changes.csv"
    )
    parser.add_argument(
        "--intervals", type=Path, default=HERE / "figure_s5_f1_change_intervals.csv"
    )
    parser.add_argument(
        "--cell-types", type=Path, default=HERE / "figure_s5_cell_type_f1_changes.csv"
    )
    parser.add_argument("--output", type=Path, required=True, help="Output directory")
    args = parser.parse_args()
    from supplement_charts import s5

    s5(args.output, args)


if __name__ == "__main__":
    main()
