"""Read-only release prerequisites and capability check."""
import hashlib
import json
import platform
import sys
from pathlib import Path

from scientia.config import ARTIFACTS, CACHE, DATA, OUTPUTS, ROOT

EXPECTED_V2_SHA256 = "DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500"


def main():
    model = ARTIFACTS / "CHEMBL220_v2.joblib"
    dataset = DATA / "processed/CHEMBL220_ic50_v2.json"
    split = DATA / "processed/CHEMBL220_split_v2.json"
    actual_hash = hashlib.sha256(model.read_bytes()).hexdigest().upper() if model.is_file() else None
    from scientia.virtual_lab import capabilities
    report = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "root": str(ROOT),
        "paths": {"data": str(DATA), "model": str(ARTIFACTS), "cache": str(CACHE), "output": str(OUTPUTS)},
        "required": {
            "python_3_12": sys.version_info[:2] == (3, 12),
            "phase2_model_hash_matches": actual_hash == EXPECTED_V2_SHA256,
            "phase2_dataset": dataset.is_file(),
            "phase2_split": split.is_file(),
        },
        "model_sha256": actual_hash,
        "optional_capabilities": capabilities(),
    }
    report["ready_core"] = all(report["required"].values())
    print(json.dumps(report, indent=2))
    return 0 if report["ready_core"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
