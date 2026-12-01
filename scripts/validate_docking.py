"""Validate the one public AChE reference redocking run; no synthetic scores."""
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rdkit import Chem
from rdkit.Chem import rdMolAlign

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/phase3"


def parse_vina_log(text):
    rows = []
    for line in text.splitlines():
        match = re.match(r"\s*(\d+)\s+(-?\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s*$", line)
        if match:
            rows.append({"mode": int(match[1]), "score_kcal_mol": float(match[2]),
                         "rmsd_from_best_lower_angstrom": float(match[3]),
                         "rmsd_from_best_upper_angstrom": float(match[4])})
    return rows


def main():
    rows = parse_vina_log((OUT / "vina_redocking.log").read_text())
    ref = Chem.RemoveHs(next(m for m in Chem.SDMolSupplier(str(ROOT / "data/structures/4EY7_E20_crystal.sdf"), removeHs=False) if m))
    poses = [Chem.RemoveHs(m) for m in Chem.SDMolSupplier(str(OUT / "4EY7_E20_redocked.sdf"), removeHs=False) if m]
    assert len(rows) == len(poses) and len(rows) >= 1
    for row, pose in zip(rows, poses):
        assert pose.GetNumAtoms() == ref.GetNumAtoms()
        row["rmsd_to_crystal_angstrom"] = float(rdMolAlign.CalcRMS(pose, ref))
    benchmark = {"status": "passed" if rows[0]["rmsd_to_crystal_angstrom"] <= 2 else "failed",
                 "reference": "4EY7 chain A, donepezil E20 A604", "target_id": "CHEMBL220",
                 "vina_version": "1.2.7", "meeko_version": "0.8.0", "seed": 42,
                 "cpu": 4, "exhaustiveness": 8, "num_modes": 9,
                 "pose_acceptance_rmsd_angstrom": 2.0, "modes": rows,
                 "score_is_experimental_affinity": False,
                 "limitations": ["One retrospective redocking target and ligand, not a prospective affinity benchmark",
                                 "Rigid receptor and specific water/protonation choices can alter ranks",
                                 "Pose RMSD uses crystallographic ligand coordinates and symmetry-aware unaligned heavy atoms"]}
    (OUT / "docking_benchmark.json").write_text(json.dumps(benchmark, indent=2))
    plt.figure(figsize=(6, 4)); plt.scatter([r["rmsd_to_crystal_angstrom"] for r in rows], [r["score_kcal_mol"] for r in rows]); plt.axvline(2, color="red", linestyle="--"); plt.xlabel("RMSD to crystal pose (Å)"); plt.ylabel("Vina score (kcal/mol)"); plt.tight_layout(); plt.savefig(OUT/"docking_benchmark.png", dpi=150); plt.close()
    print(json.dumps({"status": benchmark["status"], "best_score_kcal_mol": rows[0]["score_kcal_mol"], "best_rmsd_angstrom": rows[0]["rmsd_to_crystal_angstrom"]}))


if __name__ == "__main__":
    main()
