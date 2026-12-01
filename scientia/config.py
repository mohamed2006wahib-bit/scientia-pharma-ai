from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]


def configured_path(variable, default):
    configured = Path(os.getenv(variable, default)).expanduser()
    return (configured if configured.is_absolute() else ROOT / configured).resolve()


DATA = configured_path("SCIENTIA_DATA_DIR", "data")
CACHE = configured_path("SCIENTIA_CACHE_DIR", str(DATA / "cache"))
OUTPUTS = configured_path("SCIENTIA_OUTPUT_DIR", "outputs")
ARTIFACTS = configured_path("SCIENTIA_MODEL_DIR", "models/artifacts")
for path in (CACHE, OUTPUTS, ARTIFACTS):
    path.mkdir(parents=True, exist_ok=True)
PUBMED_LIMIT = int(os.getenv("SCIENTIA_PUBMED_LIMIT", "20"))
ACTIVITY_LIMIT = int(os.getenv("SCIENTIA_ACTIVITY_LIMIT", "1000"))
MAX_ITERATIONS = int(os.getenv("SCIENTIA_MAX_ITERATIONS", "2"))
CONTACT_EMAIL = os.getenv("SCIENTIA_CONTACT_EMAIL", "")
