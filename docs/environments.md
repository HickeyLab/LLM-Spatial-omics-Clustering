# Python environments

Run commands from the repository root with Python 3.12. Use `.venv-replay` for the B004 reviewer replay and `.venv-annotation` for the public annotation workflow. Create a separate environment for each other workflow you use.

```bash
python3.12 -m venv .venv-replay
source .venv-replay/bin/activate
```

The commands above start the replay environment. Follow the guide and install command for your workflow.

| Workflow | Install command | Guide |
| --- | --- | --- |
| Annotate clusters using marker representations | `python -m pip install '.[anndata]'` from the versioned checkout | [Annotation quickstart](annotation.md) |
| Completed B004 reviewer replay | `python -m pip install -r requirements-reviewer47.txt` | [Offline replay and expected counts](manuscript_reproduction.md#reviewer-controls-and-recalibration-replay) |
| Current B004 scoring replay and native figure exports | `python -m pip install -r requirements-publication-figures.txt` | [Scoring](manuscript_reproduction.md#current-scoring-replay) · [Artwork](manuscript_reproduction.md#manuscript-artwork-and-figure-generation) |
| Compact offline manuscript replay | `python -m pip install -r requirements-manuscript-replay.txt` | [Frozen replay inputs](../data/frozen/manuscript_replay/README.md) |
| Canonical figure notebooks | `python -m pip install -r requirements.txt` | [Notebook index](../notebooks/final_figures/README.md) |
| Specific native notebook environments | `python -m pip install -r requirements-figure-02.txt` or `python -m pip install -r requirements-figure-s03.txt` | [Figure map and stable native identifiers](figure_map.md) |
| Frozen 47-marker preparation and focused tests | `python -m pip install -r requirements-annotation47.txt` | [Offline preparation protocol](revision/primary_annotation47_one_repeat_protocol.md#offline-implementation-and-review-commands) |

The reviewer requirements include the publication-figure requirements, which include the compact replay requirements. The offline 47-marker preparation pins a newer NumPy and h5py pair than the canonical notebook environment. Use a separate environment for it.

The [test guide](../tests/README.md) lists repository checks and identifies when external inputs are needed. See the [data access guide](../data/README.md) for download locations and checksums.
