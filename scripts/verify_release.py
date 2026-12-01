"""Verify ZIP paths, per-file hashes, and required release entries."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

from scripts.build_release import NAME


def verify(zip_path):
    with zipfile.ZipFile(zip_path) as archive:
        archive.testzip()
        names = set(archive.namelist())
        prefix = NAME + "/"
        manifest = json.loads(archive.read(prefix + "RELEASE_MANIFEST.json"))
        expected = {prefix + item["path"] for item in manifest["files"]} | {prefix + "RELEASE_MANIFEST.json"}
        assert names == expected, {"missing": sorted(expected - names), "unexpected": sorted(names - expected)}
        for item in manifest["files"]:
            payload = archive.read(prefix + item["path"])
            assert len(payload) == item["bytes"], item["path"]
            assert hashlib.sha256(payload).hexdigest().upper() == item["sha256"], item["path"]
        required = {"main.py", "requirements.txt", "setup.ps1", "start.ps1", "run_demo.ps1",
                    "models/artifacts/CHEMBL220_v2.joblib", "data/processed/CHEMBL220_ic50_v2.json",
                    "openapi.json", "SCIENTIA.postman_collection.json", "BACKEND_HANDOFF.md",
                    "examples/api_response_excerpt.json"}
        assert required.issubset({item["path"] for item in manifest["files"]})
        forbidden_fragments = ("C:" + chr(92) + "Users" + chr(92), "C:/Users/" + "5-G",
                               "SCIENTIA_REVIEW_TOKEN=" + "secret")
        for item in manifest["files"]:
            if item["path"].endswith((".md", ".py", ".ps1", ".json", ".txt", ".example")):
                payload = archive.read(prefix + item["path"])
                if len(payload) < 10_000_000:
                    text = payload.decode("utf-8", errors="replace")
                    assert not any(fragment in text for fragment in forbidden_fragments), item["path"]
        return {"release": NAME, "verified_files": len(manifest["files"]), "zip_bytes": Path(zip_path).stat().st_size}


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), indent=2))
