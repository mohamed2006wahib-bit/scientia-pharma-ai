"""Validate observed ADMET-AI output shape and metadata without inventing labels."""
import json
import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/phase3"


def main():
    raw = json.loads((OUT / "admet_benchmark_raw.json").read_text())
    rows = raw["rows"]
    expected = {"HIA_Hou", "Caco2_Wang", "BBB_Martins", "CYP3A4_Veith", "hERG", "AMES", "DILI"}
    checks = []
    for row in rows:
        names = {e["endpoint_name"] for e in row["endpoints"]}
        checks.append(names == expected and all(
            math.isfinite(e["predicted_value"]) and e["model_version"] == "2.0.1"
            and e["source"].startswith("https://tdcommons.ai/")
            and (e["task_type"] != "classification" or 0 <= e["predicted_value"] <= 1)
            for e in row["endpoints"]))
    report = {"status": "passed" if rows and all(checks) else "failed", "inference_status": raw["status"],
              "model": raw["model"], "version": raw["version"], "device": raw["device"],
              "molecule_count": len(rows), "endpoints_per_molecule": len(rows[0]["endpoints"]) if rows else 0,
              "endpoints": sorted(expected), "model_inference_seconds_excluding_process_startup": raw["runtime_seconds"],
              "validation_scope": "Functional local inference and finite output shape only; no independent measured ADMET accuracy benchmark",
              "limitations": ["ADMET-AI v2 was retrained; its published v1 paper is not direct v2 validation",
                              "No compound-specific applicability domain or human outcome verification"]}
    (OUT / "admet_benchmark.json").write_text(json.dumps(report, indent=2))
    if rows:
        values = [e["predicted_value"] for e in rows[0]["endpoints"] if e.get("task_type") == "classification"]
        labels = [e["endpoint_name"] for e in rows[0]["endpoints"] if e.get("task_type") == "classification"]
        plt.figure(figsize=(7, 4)); plt.bar(labels, values); plt.ylim(0, 1); plt.ylabel("Model classification output (unitless)"); plt.xticks(rotation=30, ha="right"); plt.tight_layout(); plt.savefig(OUT / "admet_example.png", dpi=150); plt.close()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
