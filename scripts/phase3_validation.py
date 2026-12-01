"""Training-only chemical-cluster validation and separate split-conformal calibration."""
import json
import math
import time
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator
from rdkit.ML.Cluster import Butina
from sklearn.model_selection import GroupKFold, GroupShuffleSplit

from scientia.features import features
from scientia.qsar import metrics, scaffold
from scientia.uncertainty import conformal_half_width
from scripts.phase2_models import model_for


ROOT = Path(__file__).resolve().parents[1]


def overlap(train, evaluation):
    return {"canonical_smiles": len(set(train) & set(evaluation)),
            "scaffolds": len({scaffold(s) for s in train} & {scaffold(s) for s in evaluation})}


def clusters(smiles, cutoff=.6):
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)
    fps = [gen.GetFingerprint(Chem.MolFromSmiles(s)) for s in smiles]
    distances = []
    for i in range(1, len(fps)):
        distances.extend(1 - v for v in DataStructs.BulkTanimotoSimilarity(fps[i], fps[:i]))
    grouped = Butina.ClusterData(distances, len(fps), 1-cutoff, isDistData=True)
    labels = np.empty(len(smiles), dtype=int)
    for label, members in enumerate(grouped):
        labels[list(members)] = label
    return labels, fps


def max_similarities(eval_fps, fit_fps):
    return np.array([max(DataStructs.BulkTanimotoSimilarity(fp, fit_fps)) for fp in eval_fps])


def safe_metrics(y, p):
    return metrics(y, p) if len(y) >= 2 else {"mae": None, "rmse": None, "r2": None, "spearman": None}


def plot(x, y, path, xlabel, ylabel, kind="scatter"):
    plt.figure(figsize=(6, 4))
    if kind == "hist":
        plt.hist(x, bins=30)
    else:
        plt.scatter(x, y, s=8, alpha=.35)
    plt.xlabel(xlabel); plt.ylabel(ylabel); plt.tight_layout(); plt.savefig(path, dpi=150); plt.close()


def main():
    start = time.monotonic()
    data = json.loads((ROOT / "data/processed/CHEMBL220_ic50_v2.json").read_text())
    split = json.loads((ROOT / "data/processed/CHEMBL220_split_v2.json").read_text())
    by_smiles = {r["canonical_smiles"]: r for r in data["records"]}
    train, test = split["train_smiles"], split["test_smiles"]
    assert overlap(train, test) == {"canonical_smiles": 0, "scaffolds": 0}
    y = np.array([by_smiles[s]["pic50"] for s in train])
    xt = np.stack([features(s, "morgan_descriptors") for s in train])
    groups, fps = clusters(train)
    folds = GroupKFold(n_splits=3, shuffle=True, random_state=2031)
    pred = np.full(len(train), np.nan)
    sim = np.full(len(train), np.nan)
    covered = np.zeros(len(train), dtype=bool)
    widths = np.full(len(train), np.nan)
    fold_results = []
    for fold, (fit_cal, val) in enumerate(folds.split(xt, y, groups), 1):
        # Calibration is separated by scaffold from the proper fit within each cluster fold.
        fit_rel, cal_rel = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=3000+fold).split(
            xt[fit_cal], y[fit_cal], np.array([scaffold(train[i]) for i in fit_cal])))
        fit, cal = fit_cal[fit_rel], fit_cal[cal_rel]
        assert not set(groups[fit_cal]) & set(groups[val])
        assert overlap([train[i] for i in fit], [train[i] for i in cal])["scaffolds"] == 0
        model = model_for("extra_trees").fit(xt[fit], y[fit])
        q90 = conformal_half_width(y[cal], model.predict(xt[cal]))
        pred[val] = model.predict(xt[val])
        widths[val] = q90
        covered[val] = np.abs(y[val]-pred[val]) <= q90
        sim[val] = max_similarities([fps[i] for i in val], [fps[i] for i in fit])
        fold_results.append({"fold": fold, "fit": len(fit), "calibration": len(cal), "evaluation": len(val),
                             "clusters_evaluation": len(set(groups[val])), "q90_half_width": q90,
                             "metrics": metrics(y[val], pred[val]), "coverage": float(np.mean(covered[val])),
                             "mean_max_fit_tanimoto": float(np.mean(sim[val]))})
        print(f"fold {fold}: MAE={fold_results[-1]['metrics']['mae']:.3f}, coverage={fold_results[-1]['coverage']:.3f}", flush=True)
    assert np.isfinite(pred).all()
    slices = {}
    for label, mask in (("below_0.35", sim < .35), ("0.35_to_0.6", (sim >= .35)&(sim < .6)),
                        ("0.6_to_0.9", (sim >= .6)&(sim < .9)), ("at_least_0.9", sim >= .9)):
        slices[label] = {"count": int(mask.sum()), "metrics": safe_metrics(y[mask], pred[mask]),
                         "coverage": float(np.mean(covered[mask])) if mask.any() else None}
    payload = joblib.load(ROOT / "models/artifacts/CHEMBL220_v2.joblib")
    test_y = np.array([by_smiles[s]["pic50"] for s in test])
    test_p = payload["model"].predict(np.stack([features(s, payload["feature_kind"]) for s in test]))
    test_fps = [rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024).GetFingerprint(Chem.MolFromSmiles(s)) for s in test]
    test_sim = max_similarities(test_fps, fps)
    test_slices = {}
    for label, mask in (("below_0.35", test_sim < .35), ("0.35_to_0.6", (test_sim >= .35)&(test_sim < .6)),
                        ("0.6_to_0.9", (test_sim >= .6)&(test_sim < .9)), ("at_least_0.9", test_sim >= .9)):
        test_slices[label] = {"count": int(mask.sum()), "metrics": safe_metrics(test_y[mask], test_p[mask])}
    report = {"protocol": "Training-only Butina Morgan r2 1024 clusters at Tanimoto 0.6; shuffled 3-fold group CV; separate scaffold calibration within each fit fold", "model_configuration": "frozen Phase 2 selected ExtraTrees configuration, retrained per fold", "dataset_version": data["dataset_version"], "train_count": len(train), "previously_inspected_test_count": len(test), "train_test_overlap": overlap(train, test), "cluster_count": len(set(groups)), "largest_cluster": int(np.bincount(groups).max()), "folds": fold_results, "training_only_cluster_cv": metrics(y, pred), "training_only_coverage": float(np.mean(covered)), "mean_interval_width_pic50": float(np.mean(2*widths)), "training_only_similarity_slices": slices, "frozen_v2_holdout_diagnostic": {"all": metrics(test_y, test_p), "similarity_slices": test_slices}, "seconds": round(time.monotonic()-start, 2), "warning": "Butina clusters are centroid based; cross-cluster close pairs are possible. Frozen Phase 2 holdout was previously inspected and is diagnostic only."}
    out = ROOT / "outputs/phase3"; out.mkdir(parents=True, exist_ok=True)
    (out / "qsar_validation.json").write_text(json.dumps(report, indent=2))
    (out / "prediction_rows.json").write_text(json.dumps([{"canonical_smiles": train[i], "experimental_pic50": float(y[i]), "predicted_pic50": float(pred[i]), "max_fit_tanimoto": float(sim[i]), "interval_half_width_pic50": float(widths[i]), "covered": bool(covered[i]), "fold_cluster": int(groups[i])} for i in range(len(train))]))
    plot(y, pred, out/"actual_vs_predicted.png", "Experimental pIC50", "Predicted pIC50")
    plot(y-pred, None, out/"residuals.png", "Experimental minus predicted pIC50", "Count", "hist")
    plot(sim, np.abs(y-pred), out/"similarity_vs_error.png", "Maximum fit Tanimoto", "Absolute error, pIC50")
    plot(widths, np.abs(y-pred), out/"uncertainty_vs_error.png", "Conformal interval half-width, pIC50", "Absolute error, pIC50")
    print(json.dumps({k: report[k] for k in ("cluster_count", "largest_cluster", "training_only_cluster_cv", "training_only_coverage", "mean_interval_width_pic50", "seconds")}, indent=2))


if __name__ == "__main__":
    main()
