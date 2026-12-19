"""Run the upstream STELLAR encoder and transductive objective on frozen cohorts."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import ModuleType, SimpleNamespace

import numpy as np
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree
import pymetis
import torch
from torch_geometric.data import Data
from torch_geometric.loader import ClusterData, ClusterLoader


HERE = Path(__file__).resolve().parent
COMMIT = "13c81ad41d4db7cc44c3a7d2d6cd5b15c5ad2b2c"
DONORS = ('B005', 'B006', 'B008', 'B009', 'B010', 'B011', 'B012')
SEED = 1
EPOCHS = 20
PARTITIONS = 100
RADIUS = 50


class CPUClusterData(ClusterData):
    """Run PyG ClusterData with the equivalent CPU METIS backend."""

    def _metis(self, edge_index, num_nodes):
        edges = edge_index.numpy()
        adjacency = csr_matrix((np.ones(edges.shape[1], dtype=np.int8), edges), shape=(num_nodes, num_nodes))
        metis_data = pymetis.CSRAdjacency(adjacency.indptr, adjacency.indices)
        assignment = pymetis.part_graph(
            self.num_parts, adjacency=metis_data, recursive=self.recursive,
            options=pymetis.Options(seed=SEED)
        ).vertex_part
        return torch.from_numpy(np.asarray(assignment, dtype=np.int64))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, item):
    tmp = path.with_suffix(".partial")
    tmp.write_text(json.dumps(item, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def upstream_module(repo):
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if head != COMMIT:
        raise ValueError(f"Expected STELLAR {COMMIT}, received {head}")
    source_path = repo / "STELLAR.py"
    source = source_path.read_text()
    replacements = {
        "import scanpy as sc\n": "",
        "from anndata import AnnData\n": "",
        "pos_pairs.append(int(selec_idx))": "pos_pairs.append(int(selec_idx[0]))",
    }
    for old, new in replacements.items():
        if source.count(old) != 1:
            raise ValueError(f"Upstream compatibility patch mismatch: {old!r}")
        source = source.replace(old, new)
    module = ModuleType("stellar_upstream_closed_set")
    sys.path.insert(0, str(repo))
    exec(compile(source, str(source_path), "exec"), module.__dict__)
    cache = {}

    def cluster_data(graph, num_parts, recursive):
        if num_parts != PARTITIONS:
            raise ValueError("Unexpected upstream partition count")
        if id(graph) not in cache:
            cache[id(graph)] = CPUClusterData(graph, num_parts, recursive=recursive, log=False)
        return cache[id(graph)]

    def cluster_loader(batches, **kwargs):
        return ClusterLoader(batches, **{**kwargs, "num_workers": 0})

    module.ClusterData = cluster_data
    module.ClusterLoader = cluster_loader
    return module


def read_data(path, scaler_path, training=False, feature_mode="benchmark"):
    with np.load(path, allow_pickle=False) as file, np.load(scaler_path, allow_pickle=False) as scaler:
        if not np.array_equal(file["markers"], scaler["markers"]):
            raise ValueError(f"Unexpected marker names in {path}")
        if training:
            select = file["split"] == "train"
            if select.sum() != 90296:
                raise ValueError("Unexpected B004 train split")
            labels = file["truth"][select]
            if not np.array_equal(np.unique(labels), np.arange(28)):
                raise ValueError("Unexpected class coverage in B004 train split")
        else:
            if "truth" in file or "split" in file:
                raise ValueError(f"Unexpected label-bearing inference file: {path}")
            select = slice(None)
            labels = None
        raw = file["processed"][select]
        coordinates = file["coordinates"][select]
        regions = file["regions"][select]
        if feature_mode == "benchmark":
            x = ((np.arcsinh(raw / 5) - scaler["center"]) / scaler["scale"]).astype(np.float32)
        elif feature_mode == "region_z":
            x = np.empty_like(raw)
            for region in np.unique(regions):
                rows = regions == region
                values = raw[rows].astype(np.float64)
                center, scale = values.mean(axis=0), values.std(axis=0, ddof=0)
                scale[scale == 0] = 1
                x[rows] = (values - center) / scale
        else:
            raise ValueError(f"Invalid feature mode {feature_mode}")
    return x, coordinates, regions, labels


def adjacency_from_coordinates(coordinates, regions):
    pairs = []
    search_radius = np.nextafter(float(RADIUS), 0)
    for name in np.unique(regions):
        rows = np.flatnonzero(regions == name)
        nearby = cKDTree(coordinates[rows]).query_pairs(search_radius, output_type="ndarray")
        pairs.append(rows[nearby])
    edges = np.concatenate(pairs)
    return torch.from_numpy(np.ascontiguousarray(np.concatenate((edges.T, edges[:, ::-1].T), axis=1)))


def build_graph(data):
    x, coords, regions, labels = data
    graph = Data(x=torch.from_numpy(x), edge_index=adjacency_from_coordinates(coords, regions))
    if labels is not None:
        graph.y = torch.from_numpy(labels)
    return graph


@torch.no_grad()
def class_probabilities(method, graph, regions):
    """Inference on disjoint regions exactly matches full-graph message passing."""
    method.model.eval()
    output = np.empty((len(regions), method.args.num_heads), dtype=np.float32)
    edge_array = graph.edge_index.numpy()
    map_index = np.empty(len(regions), dtype=np.int64)
    for region in np.unique(regions):
        take = np.flatnonzero(regions == region)
        map_index[take] = np.arange(len(take))
        local_edges = edge_array[:, regions[edge_array[0]] == region]
        indices = torch.from_numpy(np.ascontiguousarray(map_index[local_edges]))
        spatial = Data(x=graph.x[take], edge_index=indices)
        logits, _, _ = method.model(spatial)
        output[take] = torch.softmax(logits, dim=1).cpu().numpy()
    if not np.all(np.isfinite(output)):
        raise ValueError("Non-finite STELLAR predictions")
    return output


def fit_predict(repo, data_dir, scaler, donor, output, threads, steps, feature_mode):
    module = upstream_module(repo)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.set_num_threads(threads)
    torch.set_num_interop_threads(1)
    output.mkdir(parents=True, exist_ok=True)
    suffixed = output / donor
    suffixed.mkdir(exist_ok=True)
    # The target labels are neither located nor opened in this entry point.
    training_path = data_dir / "B004.npz"
    query_path = data_dir / f"{donor}.npz"
    ref = read_data(training_path, scaler, training=True, feature_mode=feature_mode)
    query = read_data(query_path, scaler, feature_mode=feature_mode)
    source = build_graph(ref)
    target = build_graph(query)
    target.novel_label_seeds = torch.zeros(target.num_nodes, dtype=torch.long)
    data = SimpleNamespace(labeled_data=source, unlabeled_data=target)
    args = SimpleNamespace(device=torch.device("cpu"), num_heads=28, lr=0.001, wd=0.05,
                           num_seed_class=0, epochs=EPOCHS)
    method = module.STELLAR(args, data)
    optimizer = torch.optim.Adam(method.model.parameters(), lr=args.lr, weight_decay=args.wd)
    config = {
        "donor": donor, "upstream_commit": COMMIT, "upstream_source_sha256": sha(repo / "STELLAR.py"),
        "candidate_frozen_before_evaluation_labels": True,
        "seed": SEED, "planned_epochs": EPOCHS, "partitions_per_graph": PARTITIONS,
        "reference_rows": int(source.num_nodes), "reference_scope": "B004 frozen train regions only",
        "query_rows": int(target.num_nodes), "query_labels_read": False,
        "input_file_sha256": {str(p): sha(p) for p in (training_path, query_path, scaler)},
        "source_edges": int(source.num_edges), "query_edges": int(target.num_edges),
        "graph": "Within-region directed symmetric edges for Euclidean pixel distance strictly below 50",
        "features": (
            "47 arcsinh(x/5) marker features standardized with the archived B004 training scaler"
            if feature_mode == "benchmark"
            else "47 original processed marker measurement columns. Subtract the within-region mean and divide "
                 "by its population SD, with exact constant columns given scale 1. No arcsinh. "
                 "Region means and SD use expression alone. This reconstructs the published tissue z-score "
                 "approach on the exact benchmark cells."
        ),
        "output_classes": 28,
        "training": "Upstream STELLAR encoder and train_epoch objective with no novel classes",
        "adaptations": [
            "Independent transductive fit for each query donor, on all regions and cells of that donor",
            "Skip closed-set-inert Louvain and novel-class seed warmup because the seed vector is identically zero",
            "PyMETIS supplies METIS partition labels to PyG's original ClusterData",
            "Cache fixed graph partitions and run the original ClusterLoader with zero subprocess workers",
            "Scalar conversion compatibility for NumPy 2",
            "Evaluate uncertainty and final probabilities region-by-region on disjoint graphs",
        ],
        "versions": {name: importlib.metadata.version(name) for name in ("torch", "torch-geometric", "pymetis", "numpy", "scipy")},
    }
    write_json(suffixed / "configuration.json", config)
    print(f"{donor} features ready. Nodes {source.num_nodes:,} + {target.num_nodes:,}. "
          f"Directed edges {source.num_edges:,} + {target.num_edges:,}.", flush=True)

    checkpoint = suffixed / "checkpoint.pt"
    first_epoch = 0
    if checkpoint.exists():
        saved = torch.load(checkpoint, weights_only=False)
        if saved["configuration"] != config:
            raise ValueError("Checkpoint and experiment configuration disagree")
        method.model.load_state_dict(saved["model"])
        optimizer.load_state_dict(saved["optimizer"])
        torch.set_rng_state(saved["torch_rng"])
        np.random.set_state(saved["numpy_rng"])
        first_epoch = saved["epochs"]
    for epoch in range(first_epoch, min(EPOCHS, first_epoch + steps)):
        clock = time.monotonic()
        confidence = class_probabilities(method, target, query[2]).max(axis=1).mean(dtype=np.float64)
        module.STELLAR.train_epoch(method, args, method.model, args.device, data, optimizer, 1 - confidence, epoch)
        temporary = checkpoint.with_suffix(".partial")
        torch.save({
            "configuration": config, "model": method.model.state_dict(), "optimizer": optimizer.state_dict(),
            "epochs": epoch + 1, "torch_rng": torch.get_rng_state(), "numpy_rng": np.random.get_state()
        }, temporary)
        temporary.replace(checkpoint)
        print(f"{donor} epoch {epoch + 1}/{EPOCHS}, {time.monotonic() - clock:.1f}s", flush=True)

    final_epochs = min(EPOCHS, first_epoch + steps)
    if final_epochs < EPOCHS:
        return
    frozen = class_probabilities(method, target, query[2])
    pred_path = suffixed / "frozen_probabilities.npz"
    temporary = pred_path.with_suffix(".partial.npz")
    np.savez_compressed(temporary, probabilities=frozen, classes=np.arange(28))
    temporary.replace(pred_path)
    write_json(suffixed / "prediction_freeze.json", {
        "query_rows": len(frozen), "query_labels_read_before_freeze": False,
        "configuration_sha256": sha(suffixed / "configuration.json"),
        "checkpoint_sha256": sha(checkpoint), "probabilities_sha256": sha(pred_path),
        "raw_inputs_sha256": sha(query_path), "epochs": final_epochs,
    })
    print(f"{donor} predicted and sealed every target cell.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-repo", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--scaler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--donor", choices=DONORS, required=True)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--steps", type=int, default=EPOCHS)
    parser.add_argument("--feature-mode", choices=("benchmark", "region_z"), default="benchmark")
    args = parser.parse_args()
    if args.threads < 1 or args.steps < 1:
        raise ValueError("Threads and steps must be positive")
    fit_predict(args.source_repo, args.data, args.scaler, args.donor, args.output, args.threads, args.steps, args.feature_mode)


if __name__ == "__main__":
    main()
