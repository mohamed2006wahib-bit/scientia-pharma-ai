"""Build the curated redistributable release, with per-file SHA-256 manifest."""
import hashlib
import argparse
import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from scientia.config import ROOT

NAME = "SCIENTIA-AI-v1.0.0-rc1"
RELEASE = ROOT / "release"
STAGE = RELEASE / NAME
ZIP = RELEASE / f"{NAME}.zip"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def sources():
    files = []
    files += list(ROOT.glob("*.md"))
    files += list(ROOT.glob("*.ps1"))
    files += [ROOT / name for name in ("main.py", ".env.example", ".gitignore", "requirements.txt",
                                         "requirements-admet.txt", "requirements-docking.txt", "openapi.json",
                                         "SCIENTIA.postman_collection.json")]
    for folder in ("scientia", "scripts", "tests", "configs", "examples"):
        files += [p for p in (ROOT / folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"]
    files += list((ROOT / "models/artifacts").glob("*"))
    files += list((ROOT / "data/processed").glob("*"))
    files += [ROOT / "outputs/phase3/qsar_validation.json", ROOT / "outputs/phase5/pytest_final.log",
              ROOT / "outputs/phase5/pytest_final_zip.log", ROOT / "outputs/phase5/http_integration.json",
              ROOT / "outputs/phase5/final_zip_http.json", ROOT / "outputs/phase5/scenario_summary.json",
              ROOT / "outputs/phase5/extracted_online_alzheimers.json",
              ROOT / "outputs/phase5/extracted_online_parkinsons.json"]
    return sorted(set(files))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preflight", action="store_true", help="Build an isolated preliminary archive for extraction tests")
    args = parser.parse_args()
    release_dir = RELEASE / "preflight" if args.preflight else RELEASE
    stage = release_dir / NAME
    zip_path = release_dir / f"{NAME}.zip"
    release_dir.mkdir(parents=True, exist_ok=True)
    if stage.exists() or zip_path.exists():
        raise SystemExit("Release candidate already exists; verify it before replacing it manually")
    selected = sources()
    missing = [str(p.relative_to(ROOT)) for p in selected if not p.is_file()]
    if missing:
        raise SystemExit(f"Required release files missing: {missing}")
    stage.mkdir()
    records = []
    for source in selected:
        relative = source.relative_to(ROOT)
        destination = stage / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        records.append({"path": relative.as_posix(), "bytes": destination.stat().st_size, "sha256": sha256(destination)})
    manifest = {"release": NAME, "created_utc": datetime.now(timezone.utc).isoformat(),
                "python": "3.12", "core_requirements": "requirements.txt",
                "required_model_sha256": "DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500",
                "redistribution_note": "ChEMBL-derived processed data are CC BY-SA 3.0; see THIRD_PARTY_DATA.md",
                "excluded": ["raw PubMed abstract cache", "full abstract-bearing reports", "SQLite state",
                             "optional Vina executable and package directories", "virtual environments", "bytecode", "baseline duplicates"],
                "files": records}
    manifest_text = json.dumps(manifest, indent=2)
    (stage / "RELEASE_MANIFEST.json").write_text(manifest_text, encoding="utf-8")
    if not args.preflight:
        (ROOT / "RELEASE_MANIFEST.json").write_text(manifest_text, encoding="utf-8")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for source in sorted(p for p in stage.rglob("*") if p.is_file()):
            archive.write(source, arcname=f"{NAME}/{source.relative_to(stage).as_posix()}")
    info = {"release": NAME, "zip_path": str(zip_path), "zip_bytes": zip_path.stat().st_size,
            "zip_sha256": sha256(zip_path), "file_count_excluding_manifest": len(records)}
    (release_dir / "package_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
