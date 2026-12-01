"""Isolated ADMET-AI CPU inference; writes only observed model outputs."""
import argparse
import csv
import json
import time
from pathlib import Path

SELECTED = ("HIA_Hou", "Caco2_Wang", "BBB_Martins", "CYP3A4_Veith", "hERG", "AMES", "DILI")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    from admet_ai import ADMETModel
    from admet_ai.constants import DEFAULT_ADMET_PATH
    start = time.monotonic()
    smiles = json.loads(Path(args.input).read_text())
    model = ADMETModel(include_physchem=False, drugbank_path=None, num_workers=0)
    frame = model.predict(smiles=smiles)
    with Path(DEFAULT_ADMET_PATH).open() as handle:
        metadata = {row["id"]: row for row in csv.DictReader(handle)}
    rows = []
    for structure in smiles:
        values = frame.loc[structure]
        endpoints = []
        for key in SELECTED:
            if key not in values or key not in metadata:
                continue
            value = float(values[key])
            row = metadata[key]
            endpoints.append({"endpoint_name": key, "category": row["category"], "model_name": "ADMET-AI",
                              "model_version": "2.0.1", "predicted_value": value,
                              "units": None if row["units"] == "-" else row["units"],
                              "task_type": row["task_type"],
                              "prediction_type": "pretrained_model_prediction", "source": row["url"],
                              "applicability_domain": None,
                              "limitations": ["TDC-trained model prediction, not a human measurement",
                                              "No compound-specific applicability domain supplied by ADMET-AI"]})
        rows.append({"smiles": structure, "endpoints": endpoints})
    result = {"status": "completed", "model": "ADMET-AI", "version": "2.0.1",
              "device": model.device, "runtime_seconds": round(time.monotonic()-start, 2), "rows": rows}
    Path(args.output).write_text(json.dumps(result, indent=2))
    print(json.dumps({"status": result["status"], "rows": len(rows), "endpoints_per_row": len(rows[0]["endpoints"]) if rows else 0,
                      "runtime_seconds": result["runtime_seconds"]}))


if __name__ == "__main__":
    main()
