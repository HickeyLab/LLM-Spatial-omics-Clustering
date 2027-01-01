"""Rebuild the direct B004 benchmark, control analyses and manuscript tables offline."""

import argparse
import itertools
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "data/frozen"
SOURCE = ROOT / "docs/hubmap25/b004/direct25"
V = json.loads((SOURCE.parents[1] / "labels.json").read_text())
LABELS = V["choices"]
METHOD = {
    "leiden": "Leiden",
    "flowsom": "FlowSOM",
    "spatialsort": "SpatialSort",
    "pixie_tiff": "PIXIE",
}
MODELS = {
    "Astra": "GPT-6.3 Astra",
    "Opus": "Claude Opus 5.5",
    "Helium": "Gemini Helium",
    "DeepSeek": "DeepSeek V4.1 Flash 1214",
}
REGIONS = {
    "768b7adb649959b6a4e354867595032d": "Transverse colon",
    "8da8f27977d946b8c912d42c8827b55c": "Mid-jejunum",
}
ARM = "all_means_fractions"
ARMS = ["selected_names", "selected_means", "all_means", ARM]


def inputs():
    x = pd.read_csv(
        BANK / "annotation47_results_20261111/reference_cells.csv.gz", dtype=str
    )
    x = x[x.truth_label != "Noise"].copy()
    x["y"] = x.truth_label.map(V["crosswalk"])
    assert x.y.isin(LABELS).all() and not x.duplicated(["File_ID", "ID"]).any()
    test = x[x.split == "test"].copy()
    assert test.groupby("File_ID").size().to_dict() == dict(
        zip(REGIONS, [30600, 33262])
    )
    df = pd.read_csv(SOURCE / "assignments.csv", dtype={"cluster_id": str})
    settings = pd.DataFrame(json.loads((SOURCE / "settings.json").read_text()))
    assert list(settings.Model) == list(MODELS.values())
    assert len(df) == 20076 and df.code.isin(range(25)).all()
    assert df.groupby("model").request.nunique().loc[list(MODELS)].tolist() == list(
        settings.accepted_requests
    )
    for _, q in df.groupby(["model", "request"]):
        assert (
            len(q) <= 75
            and q.position.tolist() == list(range(len(q)))
            and q.method.nunique() == q.arm.nunique() == 1
        )
    pred = {}
    for (model, m, a), g in df.groupby(["model", "method", "arm"]):
        u = g.set_index("cluster_id").code.map(LABELS.__getitem__)
        assert u.index.is_unique and set(u.index) == set(x[m].unique())
        pred[model, m, a] = u.sort_index()
    assert len(pred) == 71 and set(itertools.product(MODELS, METHOD, ARMS)) <= set(pred)
    return x, test, pred, settings


def classifiers():
    df = pd.read_csv(
        BANK
        / "reviewer47_results_20261111/baselines/classifier_cluster_predictions.csv",
        dtype={"cluster_id": str},
    )
    ontology = json.loads(
        (BANK / "donor47_results_20261114/scientific_inputs/protocol.json").read_text()
    )["ontology"]
    # Keep predicted Noise as a separate column. It adds a false negative but no 26th F1 term.
    labels = [V["crosswalk"][v] or "Noise" for v in ontology]
    return {
        key: g.set_index("cluster_id").pred_label_code.map(labels.__getitem__)
        for key, g in df.groupby(["classifier", "method", "arm"])
    }


def scores(test, pred):
    rows = []
    for (model, m, a), u in pred.items():
        for field, t in test.groupby("File_ID"):
            calls = t[m].map(u)
            assert calls.isin(LABELS + ["Noise"]).all()
            hits = t.y[calls == t.y].value_counts().reindex(LABELS, fill_value=0)
            denom = (
                t.y.value_counts().add(calls.value_counts(), fill_value=0)
            ).reindex(LABELS, fill_value=0)
            rows.append(
                dict(
                    model=model,
                    method=m,
                    arm=a,
                    field=field,
                    cells=len(t),
                    correct=hits.sum(),
                    agreement_pct=100 * hits.sum() / len(t),
                    macro_f1=(2 * hits / denom.clip(lower=1)).mean(),
                )
            )
    fields = pd.DataFrame(rows)
    pooled = (
        fields.groupby(["model", "method", "arm"])
        .agg(
            cells=("cells", "sum"),
            agreement_pct=("agreement_pct", "mean"),
            macro_f1=("macro_f1", "mean"),
        )
        .reset_index()
    )
    return fields, pooled


def panels(out, test, pred, fields, pooled):
    fig = pooled[pooled.arm == ARM].copy()
    fig["clustering_method"] = fig.method.map(METHOD)
    fig.to_csv(out / "figure_3_scores.csv", index=False)
    fields[fields.arm == ARM].to_csv(out / "figure_3_scores_by_region.csv", index=False)
    pooled[pooled.arm.isin(ARMS)].to_csv(out / "figure_s8_scores.csv", index=False)
    rec = {}
    lab = sorted(LABELS)
    maps = pd.DataFrame(
        {
            model: pred[model, "leiden", ARM]
            for model in ["Helium", "Opus", "Astra", "DeepSeek"]
        }
    )
    maps.to_csv(out / "map_calls.csv")
    for mod, z in maps.items():
        t = test.leiden.map(z)
        mat = pd.crosstab(test.y, t).reindex(index=lab, columns=lab, fill_value=0)
        assert mat.values.sum() == 63862
        if mod == "Opus":
            mat.index.name = None
            mat.to_csv(out / "figure_s1_confusion_counts.csv")
            mat.div(mat.sum(axis=1), axis=0).to_csv(
                out / "figure_s1_confusion_row_fractions.csv"
            )
            g = pd.crosstab(test.leiden, test.y)
            detail = pd.DataFrame(
                dict(
                    cluster=g.index,
                    cells=g.sum(axis=1),
                    majority=g.idxmax(axis=1),
                    majority_cells=g.max(axis=1),
                    prediction=z.reindex(g.index),
                    matches=t.eq(test.y).groupby(test.leiden).sum(),
                )
            )
            detail.to_csv(out / "figure_s1_agreement_components.csv", index=False)
        rec[mod] = 100 * mat.values.diagonal() / mat.sum(axis=1)
    rd = pd.DataFrame(rec)
    rd.index.name = "label"
    rd.loc[rd.mean(axis=1).sort_values(ascending=False, kind="stable").index].to_csv(
        out / "figure_3d_leiden_recall.csv"
    )
    bounds = {
        m: np.mean(
            [
                100 * pd.crosstab(t[m], t.y).max(axis=1).sum() / len(t)
                for _, t in test.groupby("File_ID")
            ]
        )
        for m in METHOD
    }
    bars = []
    for rank, r in enumerate(
        fig.sort_values("agreement_pct", ascending=False).itertuples(), 1
    ):
        a = r.agreement_pct
        u = bounds[r.method]
        assert 0 < a < u
        bars.append(
            dict(
                display_rank=rank,
                method=r.clustering_method,
                model=MODELS[r.model],
                reference_agreement_pct=a,
                cluster_majority_upper_bound_pct=u,
                gap_to_upper_bound_pct=u - a,
                minimum_disagreement_pct=100 - u,
            )
        )
    pd.DataFrame(bars).to_csv(out / "figure_s7_agreement_components.csv", index=False)
    raw_votes(test, maps, REGIONS).to_csv(out / "figure_s2_coverage.csv", index=False)


def raw_votes(test, votes, regions):
    assert (
        set(votes.columns) == {"Helium", "Astra", "Opus", "DeepSeek"}
        and votes.index.is_unique
        and len(votes) == 300
    )
    assert (
        len(test) == 63862
        and not test.duplicated(["File_ID", "ID"]).any()
        and test.y.notna().all()
    )
    assert test.split.eq("test").all() and (test.truth_label != "Noise").all()
    assert not votes.isna().any().any() and not votes.eq("Noise").any().any()
    n = votes.eq(votes.Astra, axis=0).sum(axis=1)
    out = []
    for f, t in test.groupby("File_ID"):
        count = t.leiden.map(n)
        correct = t.leiden.map(votes.Astra).eq(t.y)
        assert count.between(1, 4).all()
        for k in range(1, 5):
            keep = count.ge(k)
            out.append(
                dict(
                    field=f,
                    votes=k,
                    eligible=len(t),
                    kept=int(keep.sum()),
                    excluded_pct=100 * (1 - keep.mean()),
                    agreement=100 * correct[keep].mean(),
                    region=regions[f],
                    correct=int(correct[keep].sum()),
                )
            )
    return pd.DataFrame(out)


def calibration(out, x, test, pred):
    """Fit only on development clusters, using identical evaluation rows for all three estimators."""
    sp = pd.read_csv(
        ROOT
        / "data/frozen/reviewer47_offline_20261110/calibration_current_bank/calibration_cluster_split.csv",
        dtype=str,
    )
    cal = []
    for m in METHOD:
        partition = sp[sp.method == m].set_index("cluster_id").partition
        dev = x[(x.split == "calibration") & x[m].map(partition).eq("development")]
        ev = test[test[m].map(partition).eq("evaluation")]
        assert set(dev[m]).isdisjoint(ev[m]) and set(dev.File_ID).isdisjoint(ev.File_ID)
        weight = dev.groupby("File_ID").File_ID.transform("size").to_numpy()
        votes = pd.DataFrame({model: pred[model, m, ARM] for model in MODELS})
        assert not votes.isna().any().any()
        for model in MODELS:
            v = votes.eq(votes[model], axis=0).sum(axis=1)
            tr = dev[m].map(votes[model]).eq(dev.y).astype(int).to_numpy()
            lr = LogisticRegression(max_iter=5000).fit(
                dev[m].map(v).to_numpy()[:, None] / 4,
                tr,
                sample_weight=len(dev) / (2 * weight),
            )
            if m == "leiden" and model == "Astra":
                assert lr.coef_[0, 0] > 0
            for field, t in ev.groupby("File_ID"):
                n = t[m].map(v).to_numpy()
                correct = t[m].map(votes[model]).eq(t.y).astype(int).to_numpy()
                assert np.isin(n, [1, 2, 3, 4]).all()
                for variant, est in [
                    ("raw", n / 4),
                    ("fitted", lr.predict_proba(n[:, None] / 4)[:, 1]),
                    ("constant", np.full(len(n), np.average(tr, weights=1 / weight))),
                ]:
                    safe = est.clip(1e-15, 1 - 1e-15)
                    cal.append(
                        dict(
                            method=m,
                            model=model,
                            region=REGIONS[field],
                            variant=variant,
                            development=len(dev),
                            test=len(n),
                            slope=lr.coef_[0, 0],
                            intercept=lr.intercept_[0],
                            brier=np.mean((correct - est) ** 2),
                            log_loss=-np.mean(
                                correct * np.log(safe)
                                + (1 - correct) * np.log(1 - safe)
                            ),
                            ece=sum(
                                abs((correct - est)[est == val].sum())
                                for val in np.unique(est)
                            )
                            / len(est),
                        )
                    )
    pd.DataFrame(cal).to_csv(out / "calibration.csv", index=False)


def tables(out, test, pred, fields, pooled, settings):
    s = pooled.set_index(["model", "method", "arm"]).agreement_pct
    s3 = []
    s5 = []
    s6 = []
    for mod in MODELS:
        for m, pretty in METHOD.items():
            b = s[mod, m, "all_means"]
            a = s[mod, m, ARM]
            s3.append([pretty, MODELS[mod], f"{b:.2f}", f"{a:.2f}", f"{a-b:+.2f}"])
    for mod in ["Opus", "Astra"]:
        for cn, k in [
            ("method_named", "Method name"),
            ("neighborhood", "Neighborhood"),
        ]:
            for m, pretty in METHOD.items():
                if (mod, m, cn) not in pred:
                    continue
                b = s[mod, m, ARM]
                a = s[mod, m, cn]
                num = (pred[mod, m, ARM] != pred[mod, m, cn]).sum()
                s5.append(
                    [
                        pretty + "–" + ("Opus 5.5" if mod == "Opus" else "Astra"),
                        k,
                        f"{b:.2f}",
                        f"{a:.2f}",
                        f"{a-b:+.2f}",
                        str(num),
                    ]
                )
    settings.iloc[:, :4].to_csv(out / "Table_S4.csv", index=False)
    cf, cs = scores(test, classifiers())
    cf.to_csv(out / "classifier_regions.csv", index=False)
    archive = pd.read_csv(SOURCE.parent / "annotations.csv").set_index(
        ["model", "method", "arm"]
    )
    current = cs.set_index(["model", "method", "arm"])
    assert len(current) == 16
    for m, pretty in METHOD.items():
        for model in ("nearest_centroid", "logistic_regression"):
            for arm, label in [
                ("all_means", "Means for all 47 markers"),
                (ARM, "Means and positive fractions for all 47 markers"),
            ]:
                r = current.loc[(model, m, arm)]
                old = archive.loc[(model, m, arm)]
                assert r.cells == old.cells == 63862 and np.allclose(
                    [r.agreement_pct, r.macro_f1],
                    [old.fixed, old.macro_f1],
                    atol=1e-12,
                    rtol=0,
                )
                s6.append(
                    [
                        pretty,
                        model.replace("_", " ").capitalize(),
                        label,
                        f"{r.agreement_pct:.2f}",
                        f"{r.macro_f1:.4f}",
                    ]
                )
    for n, rows in [(3, s3), (5, s5), (6, s6)]:
        cols = pd.read_csv(
            SOURCE.parent / "historical_display" / f"Table_S{n}.csv", nrows=0
        ).columns.str.replace("changed mapped", "changed")
        pd.DataFrame(rows, columns=cols).to_csv(out / f"Table_S{n}.csv", index=False)
    by_region = fields[fields.model == "Opus"].pivot(
        index="field", columns=["arm", "method"], values="agreement_pct"
    )
    diff = by_region.method_named - by_region[ARM]
    delta = diff.mean(axis=1)
    signs = np.array(list(itertools.product([-1, 1], repeat=2)))
    p = np.mean(abs(signs @ delta) >= abs(delta.sum()) - 1e-10)
    diff["mean_difference_pp"] = delta
    diff.to_csv(out / "opus_method_name_regions.csv")
    print(
        f"Opus method-name change {delta.mean():+.2f} pp, exact two-sided p = {p:.2f}"
    )


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    x, test, pred, settings = inputs()
    fields, pooled = scores(test, pred)
    fields.to_csv(out / "regions.csv", index=False)
    pooled.to_csv(out / "scores.csv", index=False)
    panels(out, test, pred, fields, pooled)
    tables(out, test, pred, fields, pooled, settings)
    calibration(out, x, test, pred)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    build(p.parse_args().output)
