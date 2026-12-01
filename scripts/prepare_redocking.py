"""Prepare public 4EY7 chain A and its crystallographic E20 ligand for validation."""
from pathlib import Path
import json
import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data/structures"


def main():
    lines = (DIR / "4EY7.pdb").read_text().splitlines()
    protein = [line for line in lines if line.startswith("ATOM  ") and line[21] == "A"]
    ligand = [line for line in lines if line.startswith("HETATM") and line[17:20] == "E20" and line[21] == "A"]
    assert len(ligand) == 28
    (DIR / "4EY7_chainA_protein.pdb").write_text("\n".join(protein + ["END"]) + "\n")
    (DIR / "4EY7_E20_crystal.pdb").write_text("\n".join(ligand + ["END"]) + "\n")
    template = next(m for m in Chem.SDMolSupplier(str(DIR / "E20_ideal.sdf"), removeHs=True) if m)
    observed = Chem.MolFromPDBBlock("\n".join(ligand + ["END"]) + "\n", removeHs=True, sanitize=False)
    assert observed and observed.GetNumAtoms() == 28
    Chem.SanitizeMol(observed)
    ordered = AllChem.AssignBondOrdersFromTemplate(Chem.RemoveHs(template), observed)
    assert Chem.MolToSmiles(ordered) == Chem.MolToSmiles(Chem.RemoveHs(template))
    ligand_h = Chem.AddHs(ordered, addCoords=True)
    writer = Chem.SDWriter(str(DIR / "4EY7_E20_crystal.sdf")); writer.write(ligand_h); writer.close()
    coords = np.array(ordered.GetConformer().GetPositions())
    center = coords.mean(axis=0)
    size = coords.max(axis=0)-coords.min(axis=0)+np.array([10,10,10])
    manifest = {"pdb_id": "4EY7", "protein_chain": "A", "ligand_residue": "E20 A 604", "ligand_heavy_atoms": 28,
                "structure_url": "https://www.rcsb.org/structure/4EY7", "resolution_angstrom": 2.35,
                "box_center_angstrom": center.tolist(), "box_size_angstrom": size.tolist(),
                "protein_atoms": len(protein), "ligand_smiles": Chem.MolToSmiles(ordered)}
    (DIR / "4EY7_preparation_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
