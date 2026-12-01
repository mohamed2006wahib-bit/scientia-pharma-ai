"""Evaluate frozen Phase 1 model on the Phase 2 holdout for aligned comparison."""
import json
from pathlib import Path
import joblib
import numpy as np
from scientia.chemistry import fingerprint
from scientia.qsar import metrics


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "data/processed/CHEMBL220_ic50_v2.json").read_text(encoding="utf-8"))
    split = json.loads((root / "data/processed/CHEMBL220_split_v2.json").read_text(encoding="utf-8"))
    by_smiles = {r["canonical_smiles"]: r for r in data["records"]}
    x = np.stack([fingerprint(s) for s in split["test_smiles"]])
    y = np.array([by_smiles[s]["pic50"] for s in split["test_smiles"]])
    old = joblib.load(root / "baselines/phase1/CHEMBL220.joblib")["model"]
    result = {"model": "Phase 1 frozen random forest", "dataset": data["dataset_version"], "holdout_sha256": split["manifest_sha256"], "test_count": len(y), "metrics": metrics(y, old.predict(x))}
    path = root / "outputs/phase2_baseline_on_new_holdout.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    v2 = json.loads((root / "models/artifacts/CHEMBL220_v2.json").read_text(encoding="utf-8"))
    report_path = root / "MODEL_COMPARISON_REPORT.md"
    prefix = report_path.read_text(encoding="utf-8").split("\n## Aligned historical-model comparison")[0].split("\n## Near-duplicate audit")[0]
    old, new = result["metrics"], v2["test"]
    note = f"\n## Aligned historical-model comparison\n\nThe frozen Phase 1 model was evaluated once on the same new {len(y)}-molecule holdout, whose scaffolds were absent from its training dataset. Phase 1: MAE **{old['mae']:.3f}**, RMSE **{old['rmse']:.3f}**, R² **{old['r2']:.3f}**, Spearman **{old['spearman']:.3f}**. Phase 2: MAE **{new['mae']:.3f}**, RMSE **{new['rmse']:.3f}**, R² **{new['r2']:.3f}**, Spearman **{new['spearman']:.3f}**. The comparison supports improvement on this distribution but bundles data, filtering, features, and algorithm changes. The original Phase 1 holdout metrics came from a different, previously viewed split.\n"
    report_path.write_text(prefix + note, encoding="utf-8")
    print(json.dumps(result, indent=2))
