"""Audit chemical similarity across the frozen scaffold boundary."""
import json
from pathlib import Path
import numpy as np
from scripts.phase2_models import similarities
import joblib
from scientia.features import features
from scientia.qsar import metrics

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    split = json.loads((root / "data/processed/CHEMBL220_split_v2.json").read_text(encoding="utf-8"))
    sim = similarities(split["test_smiles"], split["train_smiles"])
    data = json.loads((root / "data/processed/CHEMBL220_ic50_v2.json").read_text(encoding="utf-8"))
    by_smiles = {r["canonical_smiles"]: r["pic50"] for r in data["records"]}
    payload = joblib.load(root / "models/artifacts/CHEMBL220_v2.joblib")
    y = np.array([by_smiles[s] for s in split["test_smiles"]])
    pred = payload["model"].predict(np.stack([features(s, payload["feature_kind"]) for s in split["test_smiles"]]))
    lower = sim < .9
    stats = {"test_count": len(sim), "max_train_similarity_at_least_0.9": int(np.sum(sim >= .9)), "max_train_similarity_at_least_0.95": int(np.sum(sim >= .95)), "max_train_similarity_equal_1": int(np.sum(sim >= .999999)), "median_max_train_similarity": float(np.median(sim)), "test_similarity_below_0.9_count": int(lower.sum()), "test_similarity_below_0.9_metrics": metrics(y[lower], pred[lower])}
    (root / "outputs/near_duplicate_audit.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    report_path = root / "MODEL_COMPARISON_REPORT.md"
    prefix = report_path.read_text(encoding="utf-8").split("\n## Near-duplicate audit")[0]
    report_path.write_text(prefix + "\n## Near-duplicate audit\n\n" + "\n".join(f"- {k}: {v}" for k, v in stats.items()) + "\n\nThe holdout has no identical canonical SMILES or shared Bemis-Murcko scaffolds with training. High Tanimoto similarity can still occur across different scaffolds and may make some predictions easier. The split was not altered after this audit.\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))
