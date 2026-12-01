"""Feature definitions shared by training and inference."""
import numpy as np
from .chemistry import fingerprint, maccs, descriptors

DESCRIPTOR_KEYS = ("molecular_weight", "logp", "tpsa", "hbd", "hba", "rotatable_bonds", "ring_count", "aromatic_rings", "formal_charge")


def features(smiles, kind):
    if kind == "morgan1024_r2":
        return fingerprint(smiles)
    if kind == "morgan2048_r3":
        return fingerprint(smiles, 2048, 3)
    if kind == "maccs167":
        return maccs(smiles)
    if kind not in ("descriptors9", "morgan_descriptors"):
        raise ValueError(f"Unknown feature representation: {kind}")
    values = descriptors(smiles)
    if values is None:
        return None
    vector = np.array([values[k] for k in DESCRIPTOR_KEYS], dtype=np.float32)
    return vector if kind == "descriptors9" else np.concatenate([fingerprint(smiles), vector])
