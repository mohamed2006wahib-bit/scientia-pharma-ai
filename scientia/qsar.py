import json
import time
from pathlib import Path
import joblib
from functools import lru_cache
import numpy as np
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from scipy.stats import spearmanr
from .chemistry import fingerprint
from .config import ARTIFACTS


def scaffold(smiles):
    return MurckoScaffold.MurckoScaffoldSmiles(mol=Chem.MolFromSmiles(smiles)) or smiles


def metrics(y, pred):
    rho = spearmanr(y, pred).statistic if len(y) > 2 and np.ptp(pred) > 1e-12 and np.ptp(y) > 1e-12 else None
    return {"mae": float(mean_absolute_error(y, pred)), "rmse": float(np.sqrt(mean_squared_error(y, pred))), "r2": float(r2_score(y, pred)), "spearman": float(rho) if rho is not None and np.isfinite(rho) else None}


def train(records, target_id, min_records=40):
    if len(records) < min_records:
        raise ValueError(f"Insufficient unique molecules: {len(records)} < {min_records}")
    start = time.monotonic()
    x = np.stack([fingerprint(r["canonical_smiles"]) for r in records])
    y = np.array([r["pic50"] for r in records])
    groups = np.array([scaffold(r["canonical_smiles"]) for r in records])
    if len(set(groups)) < 5:
        raise ValueError("Insufficient distinct molecular scaffolds")
    train_idx, test_idx = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42).split(x, y, groups))
    assert not set(groups[train_idx]) & set(groups[test_idx])
    candidates = {
        "dummy": DummyRegressor(strategy="median"),
        "random_forest": RandomForestRegressor(n_estimators=100, min_samples_leaf=2, n_jobs=-1, random_state=42),
        "extra_trees": ExtraTreesRegressor(n_estimators=100, min_samples_leaf=2, n_jobs=-1, random_state=42),
    }
    # Selection uses a group-aware validation split within the training set only.
    inner_train, validation = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=43).split(x[train_idx], y[train_idx], groups[train_idx]))
    scores = {}
    for name, model in candidates.items():
        model.fit(x[train_idx][inner_train], y[train_idx][inner_train])
        scores[name] = metrics(y[train_idx][validation], model.predict(x[train_idx][validation]))
    best = min(scores, key=lambda name: scores[name]["mae"])
    model = candidates[best].fit(x[train_idx], y[train_idx])
    report = {"target_id": target_id, "dataset_size": len(records), "train_count": len(train_idx), "test_count": len(test_idx), "unique_scaffolds": len(set(groups)), "split_strategy": "80/20 group shuffle by Bemis-Murcko scaffold; internal group validation", "model": best, "validation": scores, "test": metrics(y[test_idx], model.predict(x[test_idx])), "training_seconds": round(time.monotonic()-start, 2), "parameters": model.get_params(), "units": "pIC50", "seed": 42}
    artifact = ARTIFACTS / f"{target_id}.joblib"
    joblib.dump({"model": model, "training_fingerprints": x[train_idx], "report": report}, artifact)
    (ARTIFACTS / f"{target_id}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


@lru_cache(maxsize=8)
def _load(target_id):
    return joblib.load(ARTIFACTS / f"{target_id}.joblib")


def predict(smiles, target_id):
    payload = _load(target_id)
    x = fingerprint(smiles)
    if x is None:
        raise ValueError("Invalid SMILES")
    model = payload["model"]
    estimate = float(model.predict(x.reshape(1, -1))[0])
    train_x = payload["training_fingerprints"]
    intersection = np.bitwise_and(train_x, x).sum(axis=1)
    union = np.bitwise_or(train_x, x).sum(axis=1)
    similarity = float(np.max(intersection / np.maximum(union, 1)))
    tree_sd = float(np.std([t.predict(x.reshape(1, -1))[0] for t in model.estimators_])) if hasattr(model, "estimators_") else None
    return {"predicted_pic50": estimate, "prediction_units": "pIC50", "tree_spread_pic50": tree_sd, "max_training_tanimoto": similarity, "applicability_domain": "within_similarity_threshold" if similarity >= .35 else "outside_similarity_threshold", "prediction_source_type": "ml_prediction"}
