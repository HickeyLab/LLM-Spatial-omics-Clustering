"""Run the archived Figure 4C Seurat protocol on a HuBMAP test donor."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np


BENCHMARK = Path(__file__).resolve().parent
SEED = 20261123
EXPECTED_CELLS = {"B005": 270216, "B006": 285973, "B008": 259854,
                  "B009": 325155, "B010": 192989, "B011": 219229, "B012": 289669}


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def load_subset(path, include_labels=False):
    keys = ("x", "field_id", "cell_id", "marker_names", "label_names")
    if include_labels:
        keys += ("y",)
    with np.load(path, allow_pickle=False) as archive:
        data = {key: archive[key] for key in keys}
    n_cells = len(data["cell_id"])
    if data["x"].shape != (n_cells, 47) or data["field_id"].shape != (n_cells,):
        raise ValueError(f"Unexpected marker matrix or roster dimensions for {path.name}.")
    if len(data["marker_names"]) != 47 or len(data["label_names"]) != 23:
        raise ValueError(f"Unexpected marker or label vocabulary for {path.name}.")
    if not np.isfinite(data["x"]).all():
        raise ValueError(f"Nonfinite marker values in {path.name}.")
    roster = set(zip(data["field_id"], data["cell_id"], strict=True))
    if len(roster) != n_cells:
        raise ValueError(f"Duplicate field and cell pairs in {path.name}.")
    return data, roster


def run(args):
    data = args.benchmark / "data"
    training_path = data / "B004.npz"
    query_path = data / f"{args.donor}.npz"
    training, training_roster = load_subset(training_path, include_labels=True)
    query, query_roster = load_subset(query_path)
    if training_roster & query_roster:
        raise ValueError("Training and query cell rosters overlap.")
    for key in ("marker_names", "label_names"):
        if not np.array_equal(training[key], query[key]):
            raise ValueError(f"Mismatched {key} in training and query archives.")
    n_train, n_query = len(training_roster), len(query_roster)
    if n_query != EXPECTED_CELLS[args.donor] or len(np.unique(query["field_id"])) != 8:
        raise ValueError(f"Query roster does not reproduce Figure 4B for {args.donor}.")
    train_labels = training["y"]
    trained_codes = np.unique(train_labels)
    if train_labels.shape != (n_train,) or len(trained_codes) < 2:
        raise ValueError("Expected multiple cell types in the labeled reference.")
    if not np.isin(trained_codes, np.arange(len(training["label_names"]))).all():
        raise ValueError("Reference codes are outside the shared 23 labels.")

    output = args.benchmark / "predictions"
    output.mkdir(exist_ok=True)
    basename = f"seurat_{args.donor}"
    final_path = output / f"{basename}.npz"
    provenance_path = output / f"{basename}.json"
    if final_path.exists() or provenance_path.exists():
        raise FileExistsError(f"Refusing to overwrite the recorded {args.donor} Seurat run.")

    input_hashes = {path.stem: digest(path) for path in (training_path, query_path)}
    rank = np.arange(1, n_train + 1)
    query_rank = np.arange(n_train + 1, n_train + n_query + 1)
    adapter = Path(__file__).with_name("seurat_transfer.R").resolve()
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
               MKL_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1", BLIS_NUM_THREADS="1")
    if args.r_library:
        env["R_LIBS_USER"] = str(args.r_library.resolve())

    raw_path = output / f"{basename}_r_predictions.tsv"
    versions_path = output / f"{basename}_r_versions.txt"
    freeze_path = output / f"{basename}_r_freeze.json"
    freeze = {"input_sha256": input_hashes, "adapter_sha256": digest(adapter), "seed": SEED}
    with TemporaryDirectory(prefix=f"{basename}-", dir=output) as temp:
        work = Path(temp)
        if freeze_path.exists():
            if json.loads(freeze_path.read_text()) != freeze:
                raise ValueError("Saved Seurat outputs were produced with different frozen inputs.")
        else:
            with (work / "features.f32").open("wb") as handle:
                np.ascontiguousarray(training["x"], dtype="<f4").tofile(handle)
                np.ascontiguousarray(query["x"], dtype="<f4").tofile(handle)
            np.savetxt(work / "train_1.tsv", np.column_stack([rank, train_labels]), fmt="%d", delimiter="\t")
            np.savetxt(work / "query_1.tsv", query_rank, fmt="%d")
            print(f"Running Seurat B004 to {args.donor}, {n_train:,} training and {n_query:,} query cells.", flush=True)
            with (output / f"{basename}.log").open("w") as log:
                subprocess.run([args.rscript, "--vanilla", str(adapter), str(work),
                                str(n_train + n_query), str(len(query["marker_names"])), "1", str(SEED)],
                               env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
            (work / "r_predictions.tsv").replace(raw_path)
            (work / "versions.txt").replace(versions_path)
            temp_freeze = work / "freeze.json"
            temp_freeze.write_text(json.dumps(freeze, indent=2) + "\n")
            temp_freeze.rename(freeze_path)
        assigned = np.loadtxt(raw_path, delimiter="\t", ndmin=2)
        if not np.isfinite(assigned).all() or not np.array_equal(assigned, np.floor(assigned)):
            raise ValueError("Seurat exported a noninteger prediction position, label, or PCA dimension.")
        assigned = assigned.astype(np.int64)
        if assigned.shape != (n_query, 3) or not np.array_equal(assigned[:, 0], query_rank):
            raise ValueError("Predictions differ from the frozen query roster or order.")
        if not np.isin(assigned[:, 1], trained_codes).all() or len(np.unique(assigned[:, 2])) != 1:
            raise ValueError("Unexpected transferred label or PCA dimensions.")
        seurat_version, r_version = versions_path.read_text().splitlines()
        temp_path = work / "predictions.npz"
        np.savez_compressed(temp_path, pred=assigned[:, 1], field_id=query["field_id"],
                            cell_id=query["cell_id"])
        provenance = {
            "method": "Seurat",
            "training_donor": "B004",
            "query_donor": args.donor,
            "training_cells": n_train,
            "training_labels": training["label_names"][trained_codes].tolist(),
            "eligible_query_cells": n_query,
            "query_fields": 8,
            "seed": SEED,
            "seurat_version": seurat_version,
            "r_version": r_version,
            "seurat_pcs": int(assigned[0, 2]),
            "seurat_threads": 2,
            "seurat_adapter_sha256": digest(adapter),
            "input_sha256": input_hashes,
            "predictions_sha256": digest(temp_path),
            "protocol": "Marker assay data layer, reference scaling, Seurat PCA projection and anchor label transfer",
            "query_roster_order_verified": True,
            "query_reference_labels_loaded": False,
        }
        temp_receipt = work / "provenance.json"
        temp_receipt.write_text(json.dumps(provenance, indent=2) + "\n")
        temp_path.rename(final_path)
        temp_receipt.rename(provenance_path)
        freeze_path.unlink()
        versions_path.unlink()
        raw_path.unlink()
    print(f"Wrote {final_path} and {provenance_path}.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("donor", choices=EXPECTED_CELLS)
    parser.add_argument("--benchmark", type=Path, default=BENCHMARK)
    parser.add_argument("--r-library", type=Path)
    parser.add_argument("--rscript", default="Rscript")
    args = parser.parse_args()
    prediction_dir = args.benchmark / "predictions"
    prediction_dir.mkdir(exist_ok=True)
    lock = prediction_dir / f"seurat_{args.donor}.lock"
    lock.touch(exist_ok=False)
    try:
        run(args)
    finally:
        lock.unlink()
