"""Reproduce 4EY7 reference preparation, Vina run, pose export, and RMSD check."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from scripts.prepare_redocking import main as prepare
from scripts.validate_docking import main as validate
from scientia.config import DATA, OUTPUTS
from scientia.docking import TOOLS as VINA, MEEKO_DIR

ROOT = Path(__file__).resolve().parents[1]
STRUCT = DATA / "structures"
OUT = OUTPUTS / "phase3"


def execute(args, env=None):
    process = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    if process.returncode:
        raise RuntimeError(f"Command failed ({process.returncode}): {args}\n{process.stderr[-1000:]}")
    return process.stdout + "\n" + process.stderr


def main():
    prepare()
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(MEEKO_DIR)])
    execute([sys.executable, "-m", "meeko.cli.mk_prepare_receptor", "--read_pdb", str(STRUCT/"4EY7_chainA_protein.pdb"),
             "-o", str(STRUCT/"4EY7_chainA"), "-p", "--default_altloc", "A", "--box_center", "-14.108", "-43.833", "27.670",
             "--box_size", "23.341", "15.279", "20.355", "-v"], env)
    execute([sys.executable, "-m", "meeko.cli.mk_prepare_ligand", "-i", str(STRUCT/"4EY7_E20_crystal.sdf"),
             "-o", str(STRUCT/"4EY7_E20_crystal.pdbqt")], env)
    start = time.monotonic()
    log = execute([str(VINA), "--receptor", str(STRUCT/"4EY7_chainA.pdbqt"), "--ligand", str(STRUCT/"4EY7_E20_crystal.pdbqt"),
                   "--config", str(STRUCT/"4EY7_chainA.box.txt"), "--out", str(OUT/"4EY7_E20_redocked.pdbqt"),
                   "--seed", "42", "--cpu", "4", "--exhaustiveness", "8", "--num_modes", "9"])
    elapsed = round(time.monotonic()-start, 2)
    (OUT/"vina_redocking.log").write_text(log)
    execute([sys.executable, "-m", "meeko.cli.mk_export", str(OUT/"4EY7_E20_redocked.pdbqt"),
             "-s", str(OUT/"4EY7_E20_redocked.sdf")], env)
    validate()
    (OUT/"redocking_runtime.json").write_text(json.dumps({"vina_seconds": elapsed, "seed": 42, "cpu": 4, "exhaustiveness": 8}, indent=2))


if __name__ == "__main__":
    main()
