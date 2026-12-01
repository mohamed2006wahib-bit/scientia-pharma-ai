"""Bounded AChE docking demonstration gated on a measured reference redock."""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import AllChem

from .chemistry import canonical
from .config import ROOT, DATA, OUTPUTS, configured_path

TOOLS = configured_path("SCIENTIA_VINA_EXECUTABLE", "tools/docking/vina_1.2.7_win.exe")
MEEKO_DIR = configured_path("SCIENTIA_MEEKO_DIR", ".phase3_docking")
BENCHMARK = OUTPUTS / "phase3/docking_benchmark.json"
STRUCTURES = DATA / "structures"


def available():
    if os.getenv("SCIENTIA_ENABLE_DOCKING", "1") != "1":
        return False
    if not (TOOLS.is_file() and BENCHMARK.exists() and (MEEKO_DIR / "meeko").exists() and (STRUCTURES / "4EY7_chainA.pdbqt").exists()):
        return False
    try:
        return json.loads(BENCHMARK.read_text())["status"] == "passed"
    except (OSError, ValueError, KeyError):
        return False


def _score(log):
    for line in log.splitlines():
        match = re.match(r"\s*1\s+(-?\d+(?:\.\d+)?)\s+0\s+0\s*$", line)
        if match:
            return float(match[1])
    raise ValueError("Vina produced no parseable top-mode score")


def dock_ache(smiles, timeout=90):
    normalized = canonical(smiles)
    if normalized is None:
        return {"module": "docking", "status": "failed", "score_kcal_mol": None, "reason": "invalid_smiles"}
    if not available():
        return {"module": "docking", "status": "unsupported", "score_kcal_mol": None,
                "reason": "Reference redocking benchmark or executable unavailable"}
    work = OUTPUTS / "phase3/docking_runs" / hashlib.sha256(normalized.encode()).hexdigest()[:16]
    work.mkdir(parents=True, exist_ok=True)
    record = work / "result.json"
    if record.exists():
        return json.loads(record.read_text())
    start = time.monotonic()
    try:
        mol = Chem.AddHs(Chem.MolFromSmiles(normalized))
        params = AllChem.ETKDGv3(); params.randomSeed = 42
        if AllChem.EmbedMolecule(mol, params) != 0:
            raise ValueError("RDKit 3D embedding failed")
        AllChem.MMFFOptimizeMolecule(mol, maxIters=200)
        sdf = work / "ligand.sdf"
        writer = Chem.SDWriter(str(sdf)); writer.write(mol); writer.close()
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(MEEKO_DIR)])
        prep = subprocess.run([sys.executable, "-m", "meeko.cli.mk_prepare_ligand", "-i", str(sdf), "-o", str(work / "ligand.pdbqt")], cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
        if prep.returncode:
            raise RuntimeError("Meeko ligand preparation failed: " + prep.stderr[-500:])
        run = subprocess.run([str(TOOLS), "--receptor", str(STRUCTURES / "4EY7_chainA.pdbqt"), "--ligand", str(work / "ligand.pdbqt"), "--config", str(STRUCTURES / "4EY7_chainA.box.txt"), "--out", str(work / "pose.pdbqt"), "--seed", "42", "--cpu", "2", "--exhaustiveness", "8", "--num_modes", "3"], cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        (work / "vina.log").write_text(run.stdout + "\n" + run.stderr)
        if run.returncode:
            raise RuntimeError("Vina failed: " + run.stderr[-500:])
        result = {"module": "docking", "status": "completed", "target_id": "CHEMBL220",
                  "pdb_id": "4EY7", "score_kcal_mol": _score(run.stdout), "score_type": "vina_v1.2.7_computational_score",
                  "experimental_affinity": False, "seed": 42, "exhaustiveness": 8,
                  "runtime_seconds": round(time.monotonic()-start, 2),
                  "pose_file": str((work / "pose.pdbqt").relative_to(ROOT)),
                  "reference_redocking_rmsd_angstrom": json.loads(BENCHMARK.read_text())["modes"][0]["rmsd_to_crystal_angstrom"],
                  "limitations": ["One-reference redocking does not validate prospective affinity ranking",
                                  "Rigid receptor; ligand protonation and waters are simplified"]}
        record.write_text(json.dumps(result, indent=2))
        return result
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        return {"module": "docking", "status": "failed", "score_kcal_mol": None,
                "reason": f"{type(exc).__name__}: {exc}", "runtime_seconds": round(time.monotonic()-start, 2)}
