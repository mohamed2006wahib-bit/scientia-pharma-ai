# Installation and portability

## Tested platform

Windows 11, Python 3.12.10, PowerShell, eight logical CPUs, 15.85 GiB RAM. The pinned core package was installed into a fresh `.venv_release_test` and passed the full suite. Linux setup is plausible with Python 3.12 and the same `requirements.txt`, but has **not** been tested. Windows Vina cannot run on Linux; obtain a matching platform executable and rerun reference validation before enabling docking.

## Windows setup

Unzip `SCIENTIA-AI-v1.0.0-rc1.zip`, open PowerShell in the extracted root, then run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
.\check_environment.ps1
.\run_tests.ps1
.\start.ps1
```

`setup.ps1` accepts `-PythonExecutable` and `-VenvDir` overrides. It checks Python 3.12, creates `.venv`, installs exact core versions, verifies the v2 model SHA-256 and processed dataset/split, and reports optional capabilities. It does not download Ollama models or optional scientific binaries. The expected v2 hash is `DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500`. API defaults to `127.0.0.1:8001`; override via `SCIENTIA_API_HOST` and `SCIENTIA_API_PORT`. Open `http://127.0.0.1:8001/docs` after startup.

Copy `.env.example` to a local `.env` for reference, then set environment variables in the process that launches the service. The scripts do not automatically load `.env`. Do not place a review token in Git. The core release includes `models/artifacts/*.joblib`, model metadata, and `data/processed` files. Use `python -m scripts.check_release` to inspect required paths. The package excludes raw PubMed caches and full abstract-bearing reports; online retrieval is needed for fresh research unless an authorized local cache is supplied. The saved replay demonstration needs no network: `./run_demo.ps1`. A true offline recomputation with an authorized complete cache is `./run_demo.ps1 -Mode recompute`.

## Optional scientific modules

`setup.ps1 -InstallAdmet` installs ADMET-AI 2.0.1 into `.phase3_admet`; `setup.ps1 -InstallDocking` installs Meeko 0.8.0 and Gemmi 0.7.5 into `.phase3_docking`. These options may download large dependencies. The official AutoDock Vina v1.2.7 executable is downloaded separately from the [official release page](https://github.com/forlilab/AutoDock-Vina/releases/tag/v1.2.7). Set `SCIENTIA_VINA_EXECUTABLE` if stored elsewhere. A candidate installation must reproduce the 4EY7 reference preparation and redocking benchmark before enabling docking. Optional capability checks will remain false without the local dependencies and saved validation outputs. The prior source build failed on missing Boost headers; use the official executable instead.

For the default Windows docking path, place the official `vina_1.2.7_win.exe` under `tools/docking/`. The previously validated local executable had SHA-256 `E0C4B2715E0C1A74F6E92D0F3BE0328AC97542EAFBC111E6B1EFAD897A73CCE5`; verify the downloaded file with `Get-FileHash tools/docking/vina_1.2.7_win.exe -Algorithm SHA256`. The optional reference preparation needs `data/structures/4EY7.pdb` from [RCSB 4EY7](https://files.rcsb.org/download/4EY7.pdb) and `data/structures/E20_ideal.sdf` from the [RCSB ligand dictionary](https://files.rcsb.org/ligands/download/E20_ideal.sdf). The observed source-file SHA-256 values were `6BCA2109D7B512A576458C3261E597BB5159E8FB43162C5B6C88DF71F9FCDBD2` and `1104ECC7D8BA8F51BD44E837121CB9F4F96B7FE11A0C7D9A3AFB8FC7B430EA8C`, respectively. Those URLs and hashes were rechecked before release. Run `python -m scripts.run_redocking` from the core venv after installing the optional packages and source files; enable docking only if its new local benchmark passes. The reference is a computational pose-recovery check, not proof of candidate ranking accuracy.

The original workspace retains validated optional installations and benchmarks, but they are machine-specific and are not bundled into the core ZIP. `SCIENTIA_ENABLE_ADMET=0` and `SCIENTIA_ENABLE_DOCKING=0` explicitly disable them. `SCIENTIA_OLLAMA_MODEL` is empty by default. Configure `SCIENTIA_OLLAMA_URL` and an installed local model only if separately evaluated for the intended use. See `.env.example` and `KNOWN_LIMITATIONS.md`.

## Linux outline (untested)

Create a Python 3.12 venv, install `requirements.txt`, and run `python -m scripts.check_release`, `python -m pytest tests -q`, and `python -m uvicorn main:app --host 127.0.0.1 --port 8001`. The PowerShell scripts and Windows Vina binary are Windows-specific. No Linux compatibility claim is made until the complete tests and scientific benchmark are executed there.
