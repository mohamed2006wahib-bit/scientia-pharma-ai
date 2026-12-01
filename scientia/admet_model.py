"""Isolated ADMET-AI invocation, gated on executed model inference."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from .chemistry import canonical
from .config import ROOT, OUTPUTS, configured_path

ENV_DIR = configured_path("SCIENTIA_ADMET_DIR", ".phase3_admet")
BENCHMARK = OUTPUTS / "phase3/admet_benchmark.json"
OUT = OUTPUTS / "phase3/admet_runs"


def available():
    if os.getenv("SCIENTIA_ENABLE_ADMET", "1") != "1":
        return False
    if not (ENV_DIR / "admet_ai").exists() or not BENCHMARK.exists():
        return False
    try:
        report = json.loads(BENCHMARK.read_text())
        return report.get("status") == "passed" and report.get("endpoints_per_molecule") == 7
    except (OSError, ValueError, IndexError):
        return False


def predict_batch(smiles_list, timeout=240):
    normalized = [canonical(s) for s in smiles_list]
    if not normalized or any(s is None for s in normalized):
        raise ValueError("Nonempty list of valid SMILES required")
    if not available():
        raise RuntimeError("ADMET-AI has not passed local inference validation")
    key = hashlib.sha256(json.dumps(normalized).encode()).hexdigest()[:16]
    OUT.mkdir(parents=True, exist_ok=True)
    inp, out = OUT / f"{key}_input.json", OUT / f"{key}_output.json"
    inp.write_text(json.dumps(normalized))
    if not out.exists():
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ENV_DIR)])
        env["CUDA_VISIBLE_DEVICES"] = ""
        env["OMP_NUM_THREADS"] = "2"
        process = subprocess.run([sys.executable, "-m", "scripts.admet_worker", "--input", str(inp), "--output", str(out)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=timeout)
        (OUT / f"{key}.log").write_text(process.stdout + "\n" + process.stderr)
        if process.returncode:
            raise RuntimeError("ADMET-AI inference failed: " + process.stderr[-600:])
    result = json.loads(out.read_text())
    if result.get("status") != "completed" or len(result.get("rows", [])) != len(normalized):
        raise RuntimeError("ADMET-AI returned an incomplete batch")
    return [{"module": "admet_pretrained", "status": "completed", "available": True,
             "model": "ADMET-AI", "model_version": "2.0.1", "device": result["device"],
             "endpoints": row["endpoints"], "value": None,
             "runtime_seconds_batch": result["runtime_seconds"]} for row in result["rows"]]
