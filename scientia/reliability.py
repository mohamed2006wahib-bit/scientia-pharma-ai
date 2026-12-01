"""Inference and empirical error envelope for the versioned expanded-data model."""
from functools import lru_cache
import joblib
import numpy as np
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator
from .config import ARTIFACTS
from .chemistry import canonical
from .features import features


@lru_cache(maxsize=1)
def load_v2():
    payload = joblib.load(ARTIFACTS / "CHEMBL220_v2.joblib")
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)
    payload["training_similarity_fps"] = [gen.GetFingerprint(Chem.MolFromSmiles(s)) for s in payload["train_smiles"]]
    payload["training_set"] = set(payload["train_smiles"])
    payload["evaluation_set"] = set(payload["test_smiles"])
    return payload


def predict_v2(smiles):
    payload = load_v2()
    normalized = canonical(smiles)
    if normalized is None:
        raise ValueError("Invalid SMILES")
    x = features(normalized, payload["feature_kind"]).reshape(1, -1)
    model = payload["model"]
    prediction = float(model.predict(x)[0])
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)
    fp = gen.GetFingerprint(Chem.MolFromSmiles(normalized))
    similarity = float(max(DataStructs.BulkTanimotoSimilarity(fp, payload["training_similarity_fps"])))
    q90 = payload["cv_abs_residual_q90_pic50"]
    membership = "training" if normalized in payload["training_set"] else "evaluation" if normalized in payload["evaluation_set"] else "neither"
    warnings = []
    if similarity < .35:
        warnings.append("Outside similarity-based applicability domain (Tanimoto < 0.35)")
    if membership == "training":
        warnings.append("Compound is in model training data; prediction is not prospective validation")
    if membership == "evaluation":
        warnings.append("Compound is in the held-out evaluation data; do not use for model selection")
    spread = float(np.std([tree.predict(x)[0] for tree in model.estimators_])) if hasattr(model, "estimators_") else None
    return {"predicted_pic50": prediction, "prediction_units": "pIC50", "tree_spread_pic50": spread, "max_training_tanimoto": similarity, "applicability_domain": "within_similarity_threshold" if similarity >= .35 else "outside_similarity_threshold", "prediction_source_type": "ml_prediction", "dataset_membership": membership, "model_version": payload["model_version"], "dataset_version": payload["dataset_version"], "prediction_uncertainty": {"method": "three_fold_group_cv_90th_percentile_absolute_residual", "half_width_pic50": q90, "lower_pic50": prediction-q90, "upper_pic50": prediction+q90, "heldout_coverage": payload["report"]["test"]["empirical_q90_coverage"], "calibrated_probability": None}, "reliability_warnings": warnings}
