"""Write a tiny clustered AnnData example with known profile means."""

import argparse
from pathlib import Path

import anndata
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix


def write_example(path: Path) -> None:
    measurements = np.array([
        [3.0, 0.0, 0.0],
        [1.0, 4.0, 0.0],
        [0.0, 2.0, 5.0],
        [5.0, 0.0, 2.0],
        [1.0, 6.0, 0.0],
        [0.0, 2.0, 7.0],
    ])
    data = anndata.AnnData(
        X=measurements + 10.0,
        obs=pd.DataFrame(
            {"cluster": ["007", "12", "04", "007", "12", "04"]},
            index=[f"cell-{index}" for index in range(len(measurements))],
        ),
        var=pd.DataFrame(index=["Marker A", "Marker B", "Marker C"]),
        layers={"processed": csr_matrix(measurements)},
    )
    data.write_h5ad(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    if arguments.output.exists():
        parser.error("output already exists")
    write_example(arguments.output)
