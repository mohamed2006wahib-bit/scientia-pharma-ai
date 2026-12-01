"""One-shot, group-CV model selection with a frozen external scaffold holdout."""
import json
import time
from pathlib import Path
from collections import Counter
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import pearsonr
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator
from scientia.features import features
from scientia.qsar import scaffold, metrics


FEATURES = ("morgan1024_r2", "morgan2048_r3", "maccs167", "descriptors9", "morgan_descriptors")


def model_for(name):
    if name == "dummy":
        return DummyRegressor(strategy="median")
    if name == "ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=10))
    if name == "random_forest":
        return RandomForestRegressor(n_estimators=80, min_samples_leaf=2, max_features=.5, n_jobs=4, random_state=2027)
    if name == "extra_trees":
        return ExtraTreesRegressor(n_estimators=80, min_samples_leaf=2, max_features=.5, n_jobs=4, random_state=2027)
    if name == "svr":
        return make_pipeline(StandardScaler(), SVR(C=10, epsilon=.2))
    raise ValueError(name)


def similarities(test_smiles, train_smiles):
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)
    train_fps = [gen.GetFingerprint(Chem.MolFromSmiles(s)) for s in train_smiles]
    return np.array([max(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(Chem.MolFromSmiles(s)), train_fps)) for s in test_smiles])


def main():
    root = Path(__file__).resolve().parents[1]
    dataset = json.loads((root / "data/processed/CHEMBL220_ic50_v2.json").read_text(encoding="utf-8"))
    split = json.loads((root / "data/processed/CHEMBL220_split_v2.json").read_text(encoding="utf-8"))
    if dataset["dataset_version"] != split["dataset_version"]:
        raise RuntimeError("Split manifest does not match dataset")
    by_smiles = {r["canonical_smiles"]: r for r in dataset["records"]}
    train_smiles, test_smiles = split["train_smiles"], split["test_smiles"]
    assert not set(train_smiles) & set(test_smiles)
    train_groups = np.array([scaffold(s) for s in train_smiles])
    assert not set(train_groups) & {scaffold(s) for s in test_smiles}
    y_train = np.array([by_smiles[s]["pic50"] for s in train_smiles])
    y_test = np.array([by_smiles[s]["pic50"] for s in test_smiles])
    configs = [("morgan1024_r2", "dummy"), ("morgan1024_r2", "ridge"), ("morgan1024_r2", "random_forest"), ("morgan1024_r2", "extra_trees"), ("morgan2048_r3", "ridge"), ("morgan2048_r3", "extra_trees"), ("maccs167", "extra_trees"), ("descriptors9", "extra_trees"), ("descriptors9", "svr"), ("morgan_descriptors", "ridge"), ("morgan_descriptors", "extra_trees")]
    start = time.monotonic()
    matrices = {}
    for kind in FEATURES:
        matrices[kind] = (np.stack([features(s, kind) for s in train_smiles]), np.stack([features(s, kind) for s in test_smiles]))
    folds = list(GroupKFold(n_splits=3, shuffle=True, random_state=2027).split(y_train, y_train, train_groups))
    comparisons = []
    for kind, name in configs:
        x_train = matrices[kind][0]
        oof = np.full(len(y_train), np.nan)
        fold_metrics = []
        for fit_idx, val_idx in folds:
            model = model_for(name)
            model.fit(x_train[fit_idx], y_train[fit_idx])
            oof[val_idx] = model.predict(x_train[val_idx])
            fold_metrics.append(metrics(y_train[val_idx], oof[val_idx]))
        comparisons.append({"features": kind, "model": name, "cv_mae": float(mean_absolute_error(y_train, oof)), "cv_rmse": float(np.sqrt(np.mean((y_train - oof) ** 2))), "fold_metrics": fold_metrics})
        print(f"{kind} {name} CV MAE={comparisons[-1]['cv_mae']:.3f}", flush=True)
    best = min(comparisons, key=lambda x: x["cv_mae"])
    kind, name = best["features"], best["model"]
    x_train, x_test = matrices[kind]
    # Refit CV only on training data to estimate an empirical residual envelope.
    oof = np.full(len(y_train), np.nan)
    for fit_idx, val_idx in folds:
        fold_model = model_for(name).fit(x_train[fit_idx], y_train[fit_idx])
        oof[val_idx] = fold_model.predict(x_train[val_idx])
    q90 = float(np.quantile(np.abs(y_train - oof), .9))
    model = model_for(name).fit(x_train, y_train)
    pred = model.predict(x_test)
    sim = similarities(test_smiles, train_smiles)
    test_metrics = metrics(y_test, pred)
    test_metrics["pearson"] = float(pearsonr(y_test, pred).statistic)
    test_metrics["empirical_q90_coverage"] = float(np.mean(np.abs(y_test - pred) <= q90))
    similarity_slices = {}
    for label, mask in (("below_0.35", sim < .35), ("0.35_to_0.6", (sim >= .35) & (sim < .6)), ("at_least_0.6", sim >= .6)):
        similarity_slices[label] = {"count": int(mask.sum()), "mae": float(mean_absolute_error(y_test[mask], pred[mask])) if mask.any() else None}
    activity_slices = {}
    for label, mask in (("pic50_below_5", y_test < 5), ("pic50_5_to_7", (y_test >= 5) & (y_test < 7)), ("pic50_at_least_7", y_test >= 7)):
        activity_slices[label] = {"count": int(mask.sum()), "mae": float(mean_absolute_error(y_test[mask], pred[mask])) if mask.any() else None}
    model_version = f"CHEMBL220-v2-{dataset['dataset_version'].split('-')[-1]}-{kind}-{name}"
    report = {"target_id": "CHEMBL220", "model_version": model_version, "dataset_version": dataset["dataset_version"], "split_manifest_sha256": split["manifest_sha256"], "train_count": len(train_smiles), "test_count": len(test_smiles), "test_scaffold_count": split["test_scaffold_count"], "selection_method": "Three-fold shuffled GroupKFold on training scaffolds only; minimum pooled CV MAE", "comparisons": comparisons, "selected_features": kind, "selected_model": name, "cv_empirical_abs_residual_q90_pic50": q90, "test": test_metrics, "similarity_slices": similarity_slices, "activity_slices": activity_slices, "test_max_train_tanimoto_quantiles": {str(q): float(np.quantile(sim, q)) for q in (.1, .25, .5, .75, .9)}, "training_seconds": round(time.monotonic() - start, 2), "limitations": ["Assay protocol heterogeneity persists despite confidence and quality filtering", "CV residual quantile is an empirical envelope, not a calibrated confidence probability", "New scaffold holdout intentionally differs from Phase 1 benchmark"]}
    artifact = root / "models/artifacts/CHEMBL220_v2.joblib"
    joblib.dump({"model": model, "feature_kind": kind, "model_version": model_version, "dataset_version": dataset["dataset_version"], "train_smiles": train_smiles, "test_smiles": test_smiles, "cv_abs_residual_q90_pic50": q90, "report": report}, artifact)
    (root / "models/artifacts/CHEMBL220_v2.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    plot_dir = root / "outputs/phase2_plots"
    plot_dir.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(5, 5)); plt.scatter(y_test, pred, s=8, alpha=.4); plt.plot([4, 11], [4, 11], "k--"); plt.xlabel("Experimental pIC50"); plt.ylabel("Predicted pIC50"); plt.tight_layout(); plt.savefig(plot_dir / "actual_vs_predicted.png", dpi=160); plt.close()
    plt.figure(figsize=(5, 4)); plt.hist(y_test - pred, bins=35); plt.xlabel("Residual (experimental - predicted pIC50)"); plt.ylabel("Count"); plt.tight_layout(); plt.savefig(plot_dir / "residuals.png", dpi=160); plt.close()
    plt.figure(figsize=(5, 4)); plt.hist(y_train, bins=35, alpha=.6, label="Train"); plt.hist(y_test, bins=35, alpha=.6, label="New scaffold holdout"); plt.xlabel("Experimental pIC50"); plt.ylabel("Count"); plt.legend(); plt.tight_layout(); plt.savefig(plot_dir / "activity_distribution.png", dpi=160); plt.close()
    plt.figure(figsize=(5, 4)); plt.scatter(sim, np.abs(y_test-pred), s=8, alpha=.4); plt.xlabel("Maximum training Tanimoto"); plt.ylabel("Absolute error (pIC50)"); plt.tight_layout(); plt.savefig(plot_dir / "similarity_vs_error.png", dpi=160); plt.close()
    md = ["# Model comparison report", "", f"Dataset: `{dataset['dataset_version']}`. Frozen holdout manifest SHA-256: `{split['manifest_sha256']}`. Phase 1 scaffolds were excluded from the new holdout. Selection used only three-fold group CV on training data.", "", "| Representation | Model | CV MAE | CV RMSE |", "| --- | --- | ---: | ---: |"]
    md.extend(f"| {c['features']} | {c['model']} | {c['cv_mae']:.3f} | {c['cv_rmse']:.3f} |" for c in sorted(comparisons, key=lambda x: x["cv_mae"]))
    md.extend(["", f"Selected by CV: **{kind} + {name}**. New untouched scaffold holdout: MAE {test_metrics['mae']:.3f}, RMSE {test_metrics['rmse']:.3f}, R² {test_metrics['r2']:.3f}, Spearman {test_metrics['spearman']:.3f}, Pearson {test_metrics['pearson']:.3f}.", "", f"CV 90th percentile absolute residual: {q90:.3f} pIC50; observed holdout coverage: {test_metrics['empirical_q90_coverage']:.3f}. This is an empirical error envelope, not a confidence probability.", "", "## Similarity slices", ""])
    md.extend(f"- {k}: n={v['count']}, MAE={v['mae']}" for k, v in similarity_slices.items())
    md.extend(["", "## Activity slices", ""])
    md.extend(f"- {k}: n={v['count']}, MAE={v['mae']}" for k, v in activity_slices.items())
    md.extend(["", "The Phase 1 historical holdout is different and has been viewed. Run `scripts.compare_baseline` to evaluate the frozen Phase 1 model once on this same new holdout for an aligned comparison.", ""])
    (root / "MODEL_COMPARISON_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    print(json.dumps({"selected_features": kind, "selected_model": name, "test": test_metrics, "training_seconds": report["training_seconds"], "model_version": model_version}, indent=2))


if __name__ == "__main__":
    main()
