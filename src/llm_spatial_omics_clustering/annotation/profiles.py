"""Load marker means for existing clusters without changing their measurement scale."""

import csv
import math
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Profiles:
    cluster_ids: tuple[str, ...]
    markers: tuple[str, ...]
    means: tuple[tuple[float, ...], ...]


def _validate_names(names: tuple[str, ...], kind: str) -> None:
    if not names or any(not name.strip() or not name.isprintable() for name in names):
        raise ValueError(f"Expected nonempty, printable {kind}")
    if len(set(names)) != len(names):
        raise ValueError(f"Expected unique {kind}")


def _validate_markers(markers: tuple[str, ...]) -> None:
    _validate_names(markers, "marker names")
    if "cluster_id" in markers:
        raise ValueError("'cluster_id' is reserved for cluster IDs")


def load_csv(path: Path) -> Profiles:
    """Read a wide UTF-8 CSV with cluster_id and one column per marker."""
    cluster_ids: list[str] = []
    means: list[tuple[float, ...]] = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = csv.reader(handle, strict=True)
        try:
            header = next(rows, [])
            if not header or header[0] != "cluster_id":
                raise ValueError("The first CSV column must be named 'cluster_id'")
            markers = tuple(header[1:])
            _validate_markers(markers)

            for row in rows:
                if not row:
                    continue
                if len(row) != len(header):
                    raise ValueError(f"CSV line {rows.line_num} has the wrong number of fields")
                try:
                    values = tuple(float(value) for value in row[1:])
                except ValueError as error:
                    raise ValueError(f"CSV line {rows.line_num} contains a nonnumeric value") from error
                if not all(math.isfinite(value) for value in values):
                    raise ValueError(f"CSV line {rows.line_num} contains a nonfinite value")
                cluster_ids.append(row[0])
                means.append(values)
        except csv.Error as error:
            raise ValueError(f"Invalid CSV at line {rows.line_num}: {error}") from error

    ids = tuple(cluster_ids)
    _validate_names(ids, "cluster IDs")
    return Profiles(ids, markers, tuple(means))


def load_h5ad(path: Path, *, cluster_key: str, layer: str) -> Profiles:
    """Average the selected processed AnnData measurements within existing clusters."""
    try:
        import anndata
        import numpy as np
        import pandas as pd
        from scipy.sparse import issparse
    except ImportError as error:
        raise ValueError("AnnData input requires the optional 'anndata' dependencies") from error

    if not layer.strip():
        raise ValueError("Select 'X', '.X', or a named measurement layer")
    data = anndata.read_h5ad(path)
    if data.obs.columns.tolist().count(cluster_key) != 1:
        raise ValueError(f"Expected one AnnData obs column named {cluster_key!r}")
    codes, unique = pd.factorize(data.obs[cluster_key], sort=False)
    if (codes < 0).any():
        raise ValueError("AnnData cluster assignments contain missing IDs")
    cluster_ids = tuple(str(value) for value in unique)
    _validate_names(cluster_ids, "cluster IDs")

    markers = tuple(str(value) for value in data.var_names)
    _validate_markers(markers)
    if layer in {"X", ".X"}:
        matrix = data.X
    elif layer in data.layers:
        matrix = data.layers[layer]
    else:
        raise ValueError(f"AnnData measurement layer {layer!r} is missing")
    if matrix is None:
        raise ValueError("The selected AnnData measurement matrix is missing")
    if matrix.dtype.kind not in "biuf":
        raise ValueError("AnnData measurements must be real numbers")

    # Chunk the conversion to float64, including sparse implicit zeros in the means.
    rows_per_chunk = max(1, min(4096, 1_000_000 // len(markers)))
    counts = np.bincount(codes, minlength=len(cluster_ids))
    totals = np.zeros((len(cluster_ids), len(markers)), dtype=np.float64)
    with np.errstate(over="ignore", invalid="ignore"):
        for start in range(0, data.n_obs, rows_per_chunk):
            stop = min(start + rows_per_chunk, data.n_obs)
            values = matrix[start:stop, :]
            if issparse(values):
                values = values.toarray()
            values = np.asarray(values, dtype=np.float64)
            if not np.isfinite(values).all():
                raise ValueError("AnnData measurements contain a nonfinite value")
            np.add.at(totals, codes[start:stop], values)
        means = totals / counts[:, None]
    if not np.isfinite(means).all():
        raise ValueError("AnnData cluster means exceed the supported numeric range")
    return Profiles(cluster_ids, markers, tuple(tuple(row) for row in means.tolist()))
