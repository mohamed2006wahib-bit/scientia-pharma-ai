"""Build the strict, provenance-preserving AChE dataset from cached real API records."""
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from scientia.chemistry import clean_activities
from scientia.qsar import scaffold


def main():
    root = Path(__file__).resolve().parents[1]
    activity_file = root / "data/raw/CHEMBL220_ic50_all.json"
    assay_file = root / "data/raw/CHEMBL220_assays_all.json"
    activity = json.loads(activity_file.read_text(encoding="utf-8"))
    assays = json.loads(assay_file.read_text(encoding="utf-8"))
    metadata = {a["assay_chembl_id"]: a for a in assays["records"]}
    records, quality = clean_activities(activity["records"], "CHEMBL220", metadata, strict=True)
    assert len({r["canonical_smiles"] for r in records}) == len(records)
    assay_values = defaultdict(list)
    for r in records:
        for m in r["measurements"]:
            assay_values[m["assay_id"]].append(m["pic50"])
    values = np.array([r["pic50"] for r in records])
    scaffolds = Counter(scaffold(r["canonical_smiles"]) for r in records)
    version_hash = hashlib.sha256("\n".join(f"{r['canonical_smiles']}:{r['pic50']:.6f}" for r in sorted(records, key=lambda r: r["canonical_smiles"])).encode()).hexdigest()[:12]
    dataset_version = f"CHEMBL220-IC50-direct-{version_hash}"
    quality.update({"dataset_version": dataset_version, "source_activity_retrieved_at": activity["retrieved_at"], "source_assay_retrieved_at": assays["retrieved_at"], "raw_unique_activity_ids": len({r["activity_id"] for r in activity["records"]}), "activity_distribution_pic50": {"min": float(values.min()), "q25": float(np.quantile(values, .25)), "median": float(np.median(values)), "q75": float(np.quantile(values, .75)), "max": float(values.max())}, "unique_scaffolds": len(scaffolds), "largest_scaffold_count": max(scaffolds.values()), "assays_after_filter": len(assay_values), "assay_measurement_count_top10": Counter({k: len(v) for k, v in assay_values.items()}).most_common(10), "baseline_unique_molecules": 648})
    out = root / "data/processed/CHEMBL220_ic50_v2.json"
    out.write_text(json.dumps({"source": "ChEMBL REST API", "target_id": "CHEMBL220", "dataset_version": dataset_version, "generated_at": datetime.now(timezone.utc).isoformat(), "records": records, "quality": quality}, indent=2), encoding="utf-8")
    report = root / "DATASET_QUALITY_REPORT.md"
    report.write_text("# Dataset quality report\n\n" + f"Dataset version: `{dataset_version}`. ChEMBL AChE IC50 activities and binding assay metadata were retrieved from the public REST API. Raw payloads are in `data/raw/` and dated HTTP caches are in `data/cache/`.\n\n" + "## Counts\n\n" + "\n".join(f"- {k}: {v}" for k, v in quality.items() if not isinstance(v, (dict, list))) + "\n\n## Activity distribution (pIC50)\n\n" + "\n".join(f"- {k}: {v:.3f}" for k, v in quality["activity_distribution_pic50"].items()) + "\n\n## Filtering and interpretation\n\nOnly exact positive nM IC50 values for human ChEMBL220 binding assays with direct target assignment (confidence score 9, relationship D) were kept. Flagged potential duplicates, nonstandard rows, and records with validity comments were excluded. Structures were standardized by RDKit fragment parent and uncharging. Replicates of the same standardized structure were combined by median pIC50; compounds with replicate ranges over 1 log unit were excluded after counting. Different assays may still vary in protocol, conditions, and source. ChEMBL confidence score describes target assignment, not measurement precision.\n\nThe Phase 1 sample had 648 unique usable molecules from the first 1,000 API rows. Dataset sizes and model metrics are not directly comparable without an aligned evaluation split.\n", encoding="utf-8")
    print(json.dumps({"dataset_version": dataset_version, "quality": quality, "processed_file": str(out)}, indent=2))


if __name__ == "__main__":
    main()
