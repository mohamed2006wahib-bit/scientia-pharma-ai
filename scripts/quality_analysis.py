"""Supplement the quality report with raw-field and cross-assay diagnostics."""
import json
from collections import Counter
from pathlib import Path
import numpy as np
from scientia.qsar import scaffold


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    raw = json.loads((root / "data/raw/CHEMBL220_ic50_all.json").read_text(encoding="utf-8"))["records"]
    records = json.loads((root / "data/processed/CHEMBL220_ic50_v2.json").read_text(encoding="utf-8"))["records"]
    scaffold_sizes = Counter(scaffold(r["canonical_smiles"]) for r in records)
    multi_assay = [r for r in records if len({m["assay_id"] for m in r["measurements"]}) > 1]
    assay_ranges = np.array([r["replicate_range_pic50"] for r in multi_assay])
    stats = {"raw_missing_smiles": sum(not r.get("canonical_smiles") for r in raw), "raw_censored_relations": dict(Counter(str(r.get("standard_relation")) for r in raw)), "raw_units": dict(Counter(str(r.get("standard_units")) for r in raw)), "singletons_scaffolds": sum(n == 1 for n in scaffold_sizes.values()), "scaffolds_with_2_to_4_molecules": sum(2 <= n <= 4 for n in scaffold_sizes.values()), "scaffolds_with_5_or_more_molecules": sum(n >= 5 for n in scaffold_sizes.values()), "molecules_measured_in_multiple_assays": len(multi_assay), "cross_assay_replicate_range_pic50_median": float(np.median(assay_ranges)) if len(assay_ranges) else None, "cross_assay_replicate_range_pic50_q90": float(np.quantile(assay_ranges, .9)) if len(assay_ranges) else None}
    (root / "outputs/dataset_quality_diagnostics.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    report_path = root / "DATASET_QUALITY_REPORT.md"
    prefix = report_path.read_text(encoding="utf-8").split("\n## Additional diagnostics")[0]
    report_path.write_text(prefix + "\n## Additional diagnostics\n\n" + "\n".join(f"- {k}: {v}" for k, v in stats.items()) + "\n\nAssays retain protocol and source heterogeneity. The cross-assay range is a descriptive measure among retained structures, not an estimate of universal assay error.\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))
