"""Fit the Figure 4 classical baselines on the frozen B004 reference split."""

import argparse
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path
from time import monotonic, sleep

import numpy as np


SEED = 20261123
METHODS = ("xgboost", "linear_svm", "random_forest", "adaboost")
QUERY_DONORS = ("B005", "B006", "B008", "B009", "B010", "B011", "B012")


def estimator(method, label_count):
    # Match run_benchmarks.py from the 2026-11-23 Figure 4 benchmark archive.
    if method == "xgboost":
        from xgboost import XGBClassifier

        return XGBClassifier(
            n_estimators=100, max_depth=5, learning_rate=0.1,
            tree_method="hist", n_jobs=2, random_state=SEED,
            eval_metric="mlogloss" if label_count > 2 else "logloss",
        )
    if method == "linear_svm":
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        from sklearn.svm import LinearSVC

        return make_pipeline(StandardScaler(), LinearSVC(dual="auto", random_state=SEED, max_iter=5000))
    if method == "random_forest":
        from sklearn.ensemble import RandomForestClassifier

        return RandomForestClassifier(n_estimators=100, n_jobs=2, random_state=SEED)
    if method == "adaboost":
        from sklearn.ensemble import AdaBoostClassifier

        return AdaBoostClassifier(n_estimators=100, learning_rate=1.0, random_state=SEED)
    raise ValueError(f"Unsupported classifier: {method}")


def sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def available_donors(data_dir, donors, wait_seconds):
    pending = list(donors)
    deadline = monotonic() + wait_seconds
    while pending:
        for donor in pending.copy():
            if (data_dir / f"{donor}.npz").is_file():
                pending.remove(donor)
                yield donor
        if pending:
            if monotonic() >= deadline:
                raise FileNotFoundError(f"Staged query files missing for {', '.join(pending)}.")
            sleep(2)


def run(method, data_dir, output_dir, donors, wait_seconds=0):
    from threadpoolctl import threadpool_limits

    start = monotonic()
    source_path = data_dir / "B004.npz"
    with np.load(source_path, allow_pickle=False) as reference:
        source_features, source_labels = reference["x"], reference["y"]
        marker_names, label_names = reference["marker_names"], reference["label_names"]
        source_ids = set(zip(reference["field_id"], reference["cell_id"], strict=True))
    if len(source_ids) != len(source_labels) or len(label_names) != 23 or len(marker_names) != 47:
        raise ValueError("B004 reference does not match the frozen marker, label, or cell roster.")
    if source_features.shape != (len(source_labels), len(marker_names)) or not np.isfinite(source_features).all():
        raise ValueError("Malformed B004 marker matrix.")
    if np.any((source_labels < 0) | (source_labels >= len(label_names))):
        raise ValueError("B004 training labels must be in the shared vocabulary.")

    labels, encoded = np.unique(source_labels, return_inverse=True)
    model = estimator(method, len(labels))
    print(f"{method}: fitting {len(encoded):,} B004 cells with {len(labels)} observed labels", flush=True)
    with threadpool_limits(limits=2):
        model.fit(source_features, encoded)
    package = "xgboost" if method == "xgboost" else "scikit-learn"
    provenance = {
        "method": method,
        "package": package,
        "package_version": version(package),
        "seed": SEED,
        "reference": "B004 frozen training fields",
        "reference_sha256": sha256(source_path),
        "training_cells": len(encoded),
        "training_labels": label_names[labels].tolist(),
        "markers": marker_names.tolist(),
        "estimator": repr(model),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    for donor in available_donors(data_dir, donors, wait_seconds):
        query_path = data_dir / f"{donor}.npz"
        with np.load(query_path, allow_pickle=False) as query:
            if not np.array_equal(query["marker_names"], marker_names) or not np.array_equal(query["label_names"], label_names):
                raise ValueError(f"{donor}: marker or label vocabulary differs from B004.")
            field_ids, cell_ids, features = query["field_id"], query["cell_id"], query["x"]
            query_ids = set(zip(field_ids, cell_ids, strict=True))
            if len(query_ids) != len(cell_ids) or query_ids & source_ids:
                raise ValueError(f"{donor}: invalid query cell roster or overlap with B004.")
            if features.shape != (len(cell_ids), len(marker_names)) or not np.isfinite(features).all():
                raise ValueError(f"{donor}: malformed query marker matrix.")
            with threadpool_limits(limits=2):
                predicted = labels[model.predict(features).astype(np.int64)]
        path = output_dir / f"{method}_{donor}.npz"
        temporary = path.with_suffix(".tmp.npz")
        np.savez_compressed(temporary, pred=predicted, field_id=field_ids, cell_id=cell_ids)
        temporary.replace(path)
        record = {
            **provenance,
            "query_donor": donor,
            "query_cells": len(predicted),
            "query_sha256": sha256(query_path),
            "prediction_sha256": sha256(path),
            "elapsed_seconds": round(monotonic() - start, 2),
        }
        receipt = path.with_suffix(".json")
        temporary = receipt.with_suffix(".tmp.json")
        temporary.write_text(json.dumps(record, indent=2) + "\n")
        temporary.replace(receipt)
        print(f"{method}: froze {len(predicted):,} predictions for {donor}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=METHODS)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--donors", nargs="+", choices=QUERY_DONORS, default=QUERY_DONORS)
    parser.add_argument("--wait-seconds", type=float, default=0)
    args = parser.parse_args()
    run(args.method, args.data_dir, args.output_dir, args.donors, args.wait_seconds)
