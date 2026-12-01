"""Fix a never-before-evaluated set of scaffolds for the expanded dataset."""
import hashlib
import json
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from scientia.qsar import scaffold


def main():
    root = Path(__file__).resolve().parents[1]
    dataset = json.loads((root / "data/processed/CHEMBL220_ic50_v2.json").read_text(encoding="utf-8"))
    baseline = json.loads((root / "baselines/phase1/CHEMBL220_ic50.json").read_text(encoding="utf-8"))
    out = root / "data/processed/CHEMBL220_split_v2.json"
    if out.exists():
        raise RuntimeError("Split is immutable; existing manifest will not be overwritten")
    old_groups = {scaffold(r["canonical_smiles"]) for r in baseline["records"]}
    records = dataset["records"]
    groups = np.array([scaffold(r["canonical_smiles"]) for r in records])
    eligible = np.array([i for i, g in enumerate(groups) if g not in old_groups])
    _, holdout_local = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=2027).split(eligible, groups=groups[eligible]))
    test_groups = set(groups[eligible[holdout_local]])
    train = [r["canonical_smiles"] for r, g in zip(records, groups) if g not in test_groups]
    test = [r["canonical_smiles"] for r, g in zip(records, groups) if g in test_groups]
    assert not test_groups & old_groups
    assert not set(train) & set(test)
    manifest = {"dataset_version": dataset["dataset_version"], "seed": 2027, "strategy": "GroupShuffleSplit of scaffolds absent from Phase 1 dataset; 20% of eligible rows held out; all Phase 1 scaffolds retained in training", "train_smiles": train, "test_smiles": test, "train_count": len(train), "test_count": len(test), "test_scaffold_count": len(test_groups), "phase1_scaffold_count": len(old_groups)}
    manifest["manifest_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k not in ("train_smiles", "test_smiles")}, indent=2))


if __name__ == "__main__":
    main()
