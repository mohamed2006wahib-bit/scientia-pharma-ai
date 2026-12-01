import json
import os
import re
import hmac
from contextlib import asynccontextmanager
import sqlite3
import uuid
from datetime import datetime, timezone
from fastapi import BackgroundTasks, FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from .config import ARTIFACTS, OUTPUTS, ROOT
from .workflow_v2 import run
from .chemistry import descriptors, screen_properties
from .qsar import predict
from .reliability import predict_v2
from .schemas import ResearchResult
from .virtual_lab import capabilities as lab_capabilities, molecular_intelligence, molecular_properties, chemical_similarity, scientific_reliability, admet, docking, evaluate
from .docking import available as docking_available
from . import memory
from .planner import make_plan

DB = ROOT / "jobs.sqlite3"


def connect():
    db = sqlite3.connect(DB, timeout=30)
    db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, disease TEXT NOT NULL, status TEXT NOT NULL, error TEXT, updated_at TEXT NOT NULL)")
    return db


def set_job(research_id, disease, status, error=None):
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO jobs VALUES (?, ?, ?, ?, ?)", (research_id, disease, status, error, datetime.now(timezone.utc).isoformat()))


def job(research_id):
    with connect() as db:
        row = db.execute("SELECT id, disease, status, error, updated_at FROM jobs WHERE id=?", (research_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Unknown research_id")
    return dict(zip(["research_id", "disease", "status", "error", "updated_at"], row))


class ResearchRequest(BaseModel):
    disease: str = Field(min_length=3, max_length=200)

    @field_validator("disease")
    @classmethod
    def valid_objective(cls, value):
        make_plan(value)
        return value.strip()


class ScreeningRequest(BaseModel):
    target_id: str
    smiles: list[str] = Field(min_length=1, max_length=100)
    model_version: str | None = None


def background_run(disease, research_id):
    try:
        set_job(research_id, disease, "retrieving_evidence")
        result = run(disease, research_id, on_status=lambda status: set_job(research_id, disease, status))
        set_job(research_id, disease, result["status"])
    except Exception as exc:
        set_job(research_id, disease, "failed", f"{type(exc).__name__}: {exc}")


def mark_interrupted_jobs():
    with connect() as db:
        db.execute("UPDATE jobs SET status='interrupted',error='Process restarted before job completion',updated_at=? WHERE status NOT IN ('completed','partially_completed','failed','interrupted')", (datetime.now(timezone.utc).isoformat(),))


@asynccontextmanager
async def lifespan(_app):
    mark_interrupted_jobs()
    yield


app = FastAPI(title="SCIENTIA AI", version="1.0", lifespan=lifespan)
origins = [s.strip() for s in os.getenv("SCIENTIA_CORS_ORIGINS", "http://localhost:3000").split(",") if s.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "schema_version": "1.0"}


@app.get("/api/v1/capabilities")
def capabilities():
    return {"literature": "PubMed abstracts", "activities": "ChEMBL human binding-assay IC50", "qsar": "scaffold split regression", "docking": docking_available(), "llm": "optional Ollama; set SCIENTIA_OLLAMA_MODEL" if os.getenv("SCIENTIA_OLLAMA_MODEL") else "disabled", "schema_version": "1.0", "virtual_lab": lab_capabilities()}


@app.get("/api/v1/virtual-lab/capabilities")
def virtual_lab_capabilities():
    return lab_capabilities()


class VirtualLabRequest(BaseModel):
    smiles: str = Field(min_length=1, max_length=1000)
    target_id: str = "CHEMBL220"
    run_docking: bool = False
    run_admet: bool = False


@app.post("/api/v1/virtual-lab/evaluate")
def virtual_lab_evaluate(request: VirtualLabRequest):
    properties = molecular_properties(request.smiles)
    if properties["status"] == "failed":
        raise HTTPException(422, "Invalid SMILES")
    if request.target_id != "CHEMBL220":
        qsar_result = {"module": "qsar", "status": "unsupported", "value": None, "reason": "No validated model for target"}
        prediction = {}
    else:
        prediction = predict_v2(request.smiles)
        qsar_result = {"module": "qsar", "status": "completed", "value": prediction}
    docking_result = docking(request.smiles, execute=request.run_docking) if request.target_id == "CHEMBL220" else {"module": "docking", "status": "unsupported", "score_kcal_mol": None, "reason": "No validated receptor for target"}
    modules = {"molecular_intelligence": molecular_intelligence(request.smiles),
            "molecular_properties": properties,
            "qsar": qsar_result, "admet_pretrained": admet(request.smiles, execute=request.run_admet),
            "docking": docking_result, "chemical_similarity": chemical_similarity(prediction),
            "scientific_reliability": scientific_reliability(prediction)}
    scientific = evaluate({**prediction, "virtual_lab": modules})
    modules["multi_model_evaluation"] = {"module": "multi_model_evaluation", "status": "completed",
                                         "value": scientific}
    return {"schema_version": "1.0", "canonical_smiles": modules["molecular_intelligence"]["value"],
            "target_id": request.target_id, "modules": modules,
            "scientific_evaluation": scientific}


@app.post("/api/v1/research", status_code=202)
def create_research(request: ResearchRequest, tasks: BackgroundTasks):
    research_id = str(uuid.uuid4())
    set_job(research_id, request.disease, "queued")
    tasks.add_task(background_run, request.disease, research_id)
    return {"research_id": research_id, "status": "queued"}


@app.get("/api/v1/research-history")
def research_history():
    return memory.list_sessions()


@app.post("/api/v1/research-plan")
def research_plan(request: ResearchRequest):
    return make_plan(request.disease)


@app.get("/api/v1/research/{research_id}")
@app.get("/api/v1/research/{research_id}/status")
def research_status(research_id: str):
    return job(research_id)


def result(research_id):
    job(research_id)
    path = OUTPUTS / f"{research_id}.json"
    if not path.exists():
        raise HTTPException(409, "Research result is not ready")
    report = json.loads(path.read_text(encoding="utf-8"))
    try:
        report["human_review_status"] = memory.session(research_id)["review_status"]
    except KeyError:
        pass
    return report


@app.get("/api/v1/research/{research_id}/plan")
def research_plan_for_job(research_id: str):
    report = result(research_id)
    return report.get("research_plan")


@app.get("/api/v1/research/{research_id}/execution-history")
def execution_history(research_id: str):
    job(research_id)
    try:
        return memory.history(research_id)
    except KeyError:
        raise HTTPException(404, "No execution history for research_id")


@app.get("/api/v1/research/{research_id}/memory")
def research_memory(research_id: str):
    job(research_id)
    try:
        saved = json.loads((ARTIFACTS / "CHEMBL220_v2.json").read_text()) if (ARTIFACTS / "CHEMBL220_v2.json").exists() else {}
        return memory.session(research_id, saved.get("model_version") if "alzheimer" in job(research_id)["disease"].lower() else None,
                              saved.get("dataset_version") if "alzheimer" in job(research_id)["disease"].lower() else None)
    except KeyError:
        raise HTTPException(404, "No memory for research_id")


class ReviewRequest(BaseModel):
    decision: str


@app.get("/api/v1/research/{research_id}/review")
def review_status(research_id: str):
    job(research_id)
    try:
        return {"research_id": research_id, "status": memory.session(research_id)["review_status"]}
    except KeyError:
        raise HTTPException(404, "No review state for research_id")


@app.post("/api/v1/research/{research_id}/review")
def submit_review(research_id: str, request: ReviewRequest, x_review_token: str | None = Header(default=None)):
    return _submit_review(research_id, request, x_review_token)


def _submit_review(research_id, request, token):
    configured = os.getenv("SCIENTIA_REVIEW_TOKEN")
    if not configured:
        raise HTTPException(503, "Human review is disabled until a review token is configured")
    if not token or not hmac.compare_digest(token, configured):
        raise HTTPException(403, "Invalid review credential")
    job(research_id)
    try:
        memory.review(research_id, request.decision)
    except KeyError:
        raise HTTPException(404, "No review state for research_id")
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return {"research_id": research_id, "status": request.decision}


@app.get("/api/v1/research/{research_id}/results", response_model=ResearchResult)
def research_result(research_id: str):
    return result(research_id)


@app.get("/api/v1/research/{research_id}/hypotheses")
def research_hypotheses(research_id: str):
    return result(research_id)["hypotheses"]


@app.get("/api/v1/research/{research_id}/candidates")
def research_candidates(research_id: str):
    return result(research_id)["compound_candidates"]


@app.get("/api/v1/models")
def models():
    return [p.stem for p in ARTIFACTS.glob("*.json")]


@app.get("/api/v1/models/{model_id}/metrics")
def model_metrics(model_id: str):
    if not re.fullmatch(r"CHEMBL[0-9]+(?:_v2)?", model_id):
        raise HTTPException(400, "Invalid model ID")
    path = ARTIFACTS / f"{model_id}.json"
    if not path.exists():
        raise HTTPException(404, "Unknown model ID")
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/api/v1/screening")
def screening(request: ScreeningRequest):
    if not re.fullmatch(r"CHEMBL[0-9]+", request.target_id):
        raise HTTPException(400, "Invalid target ID")
    artifact_id = request.target_id + ("_v2" if request.model_version == "v2" else "")
    if request.model_version not in (None, "v2"):
        raise HTTPException(400, "Unsupported model version")
    if request.model_version == "v2" and request.target_id != "CHEMBL220":
        raise HTTPException(404, "Target model unavailable")
    if not (ARTIFACTS / f"{artifact_id}.joblib").exists():
        raise HTTPException(404, "Target model unavailable")
    out = []
    for smiles in request.smiles:
        desc = descriptors(smiles)
        if desc is None:
            out.append({"smiles": smiles, "error": "invalid_smiles"})
        else:
            prediction = predict_v2(smiles) if request.model_version == "v2" else predict(smiles, request.target_id)
            out.append({"smiles": smiles, "molecular_descriptors": desc, "preliminary_screening": screen_properties(desc), **prediction})
    return {"target_id": request.target_id, "model_version": request.model_version or "phase1", "candidates": out}
