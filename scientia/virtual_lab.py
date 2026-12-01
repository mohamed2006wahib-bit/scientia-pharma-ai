"""Independent, typed computational components. Unavailable results stay explicit."""
import subprocess
from .chemistry import canonical, descriptors, screen_properties
from .docking import available as docking_available, dock_ache
from .admet_model import available as admet_available, predict_batch as admet_predict_batch


def capabilities():
    return {
        "molecular_intelligence": {"available": True, "method": "RDKit structure standardization"},
        "molecular_properties": {"available": True, "method": "RDKit calculated descriptors"},
        "chemical_similarity": {"available": True, "method": "Morgan radius 2 Tanimoto"},
        "qsar": {"available": True, "method": "CHEMBL220_v2 Extra Trees; target-specific"},
        "scientific_reliability": {"available": True, "method": "similarity and group-CV residual envelope"},
        "multi_model_evaluation": {"available": True, "method": "separate typed metrics; no composite probability"},
        "admet_pretrained": {"available": admet_available(), "method": "ADMET-AI 2.0.1 isolated CPU inference" if admet_available() else None,
                             "reason": None if admet_available() else "ADMET-AI has not passed local inference validation"},
        "docking": {"available": docking_available(), "method": "Vina 1.2.7; 4EY7 one-reference redocking" if docking_available() else None,
                    "reason": None if docking_available() else "Validated reference redocking or executable unavailable"},
    }


def unavailable(module, reason=None):
    info = capabilities()[module]
    return {"module": module, "status": "unsupported", "available": False,
            "value": None, "reason": reason or info["reason"]}


def molecular_intelligence(smiles):
    normalized = canonical(smiles)
    if normalized is None:
        return {"module": "molecular_intelligence", "status": "failed", "value": None,
                "reason": "invalid_smiles"}
    return {"module": "molecular_intelligence", "status": "completed", "value": normalized,
            "source": "RDKit fragment-parent and uncharger standardization"}


def chemical_similarity(prediction):
    value = prediction.get("max_training_tanimoto")
    return {"module": "chemical_similarity", "status": "completed" if value is not None else "unsupported",
            "value": value, "units": "Morgan radius-2 1024-bit Tanimoto",
            "applicability_domain": prediction.get("applicability_domain") if value is not None else None,
            "threshold": .35, "source": "CHEMBL220_v2 training structures" if value is not None else None}


def scientific_reliability(prediction):
    uncertainty = prediction.get("prediction_uncertainty")
    domain = prediction.get("applicability_domain")
    return {"module": "scientific_reliability", "status": "completed" if uncertainty else "unsupported",
            "value": uncertainty, "dataset_membership": prediction.get("dataset_membership"),
            "abstain_from_qsar_prioritization": domain != "within_similarity_threshold",
            "warnings": prediction.get("reliability_warnings", []),
            "limitation": "Historical group-CV residual envelope; Phase 3 cluster calibration is a separate validation study"}


def molecular_properties(smiles):
    normalized = canonical(smiles)
    if normalized is None:
        return {"module": "molecular_properties", "status": "failed", "available": True,
                "value": None, "reason": "invalid_smiles"}
    values = descriptors(normalized)
    return {"module": "molecular_properties", "status": "completed", "available": True,
            "value": values, "prediction_type": "calculated_descriptor", "source": "RDKit",
            "heuristics": screen_properties(values)}


def admet(smiles, execute=False):
    if canonical(smiles) is None:
        return {"module": "admet_pretrained", "status": "failed", "available": False,
                "endpoints": [], "value": None, "reason": "invalid_smiles"}
    if not admet_available():
        return {**unavailable("admet_pretrained"), "endpoints": []}
    if not execute:
        return {"module": "admet_pretrained", "status": "skipped", "available": True,
                "endpoints": [], "reason": "Bounded optional execution not requested"}
    try:
        return admet_predict_batch([smiles])[0]
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        return {"module": "admet_pretrained", "status": "failed", "available": True,
                "endpoints": [], "reason": f"{type(exc).__name__}: {exc}"}


def docking(smiles, execute=False):
    if canonical(smiles) is None:
        return {"module": "docking", "status": "failed", "available": False,
                "score_kcal_mol": None, "reason": "invalid_smiles"}
    if not docking_available():
        return {**unavailable("docking"), "score_kcal_mol": None}
    if not execute:
        return {"module": "docking", "status": "skipped", "available": True,
                "score_kcal_mol": None, "reason": "Bounded optional execution not requested"}
    return {**dock_ache(smiles), "available": True}


def evaluate(candidate):
    """Preserve dimensional metrics without adding them into a pseudo-probability."""
    prediction = candidate.get("predicted_pic50")
    similarity = candidate.get("max_training_tanimoto")
    uncertainty = candidate.get("prediction_uncertainty") or {}
    domain = candidate.get("applicability_domain")
    abstain = prediction is None or similarity is None or domain != "within_similarity_threshold"
    docking_result = candidate.get("virtual_lab", {}).get("docking", {}) if candidate.get("virtual_lab") else {}
    admet_result = candidate.get("virtual_lab", {}).get("admet_pretrained", {}) if candidate.get("virtual_lab") else {}
    components = {
        "qsar_pic50": {"value": prediction, "units": "pIC50", "type": "ml_prediction"},
        "max_training_tanimoto": {"value": similarity, "units": "unitless", "type": "chemical_similarity"},
        "uncertainty_half_width_pic50": {"value": uncertainty.get("half_width_pic50"),
                                           "units": "pIC50", "type": "empirical_error_envelope"},
        "docking_score_kcal_mol": {"value": docking_result.get("score_kcal_mol"), "units": "kcal/mol",
                                    "type": "computed_docking_score" if docking_result.get("status") == "completed" else "unavailable"},
        "admet_model_predictions": {"value": admet_result.get("endpoints") if admet_result.get("status") == "completed" else None,
                                    "units": "per_endpoint", "type": "pretrained_model_predictions" if admet_result.get("status") == "completed" else "unavailable"},
    }
    return {"status": "requires_additional_evidence" if abstain else "completed_computational_evaluation",
            "abstain_from_qsar_prioritization": abstain, "components": components,
            "missing_data": (["docking_result"] if docking_result.get("status") != "completed" else []) +
                            (["pretrained_admet"] if admet_result.get("status") != "completed" else []) + ["experimental_validation"],
            "limitations": ["Computational QSAR activity is not clinical efficacy or safety",
                            "Similarity threshold is a heuristic applicability indicator"]}
