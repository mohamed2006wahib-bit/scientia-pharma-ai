"""Retrieve all current AChE IC50 and binding-assay pages with dated provenance."""
import json
from datetime import datetime, timezone
from pathlib import Path
from scientia.retrieval import chembl_activities, chembl_assays
from scientia.config import CACHE


def source_date(resource):
    dates = []
    for path in CACHE.glob("*.json"):
        saved = json.loads(path.read_text(encoding="utf-8"))
        if f"/data/{resource}.json" in saved.get("url", ""):
            dates.append(saved["retrieved_at"])
    return min(dates) if dates else None


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "data/raw"
    out.mkdir(parents=True, exist_ok=True)
    activities = chembl_activities("CHEMBL220")
    assays = chembl_assays("CHEMBL220")
    assert len({r["activity_id"] for r in activities}) == len(activities)
    assert len({r["assay_chembl_id"] for r in assays}) == len(assays)
    stamp = datetime.now(timezone.utc).isoformat()
    (out / "CHEMBL220_ic50_all.json").write_text(json.dumps({"source": "ChEMBL REST API", "target_id": "CHEMBL220", "retrieved_at": source_date("activity"), "assembled_at": stamp, "records": activities}), encoding="utf-8")
    (out / "CHEMBL220_assays_all.json").write_text(json.dumps({"source": "ChEMBL REST API", "target_id": "CHEMBL220", "retrieved_at": source_date("assay"), "assembled_at": stamp, "records": assays}), encoding="utf-8")
    print(json.dumps({"activities": len(activities), "assays": len(assays), "retrieved_at": stamp}))
