# Sentinel Face - cancellable templates (local project)

## 1. One-time setup (installs Python 3.11 + all packages into `.venv`)
- Windows: double-click `setup.bat`
- Linux / macOS: `./setup.sh`

Uses [uv](https://astral.sh/uv) (installed automatically) so you do not need Python installed. Picks `onnxruntime-gpu` if an NVIDIA GPU is found, else CPU.
If `insightface` fails to build on Windows, install "Microsoft C++ Build Tools" and rerun `setup.bat`.

## 2. Run the notebook
`run_jupyter.bat` / `./run_jupyter.sh` -> choose the kernel **Sentinel Face (.venv)** -> Run All.

- To reuse the results already computed on Kaggle, copy `sentinel_work_lfw`, `sentinel_work_celebrity`, `sentinel_work_pins`, `sentinel_work_casia` (and `insightface/`) next to the notebook. Cached datasets are not recomputed (`FORCE_RERUN = False`).
- Without cached folders the notebook downloads the datasets. PINS/CASIA need Kaggle credentials (`~/.kaggle/kaggle.json` or `KAGGLE_USERNAME` + `KAGGLE_KEY`); the Hugging Face dataset may use `HF_TOKEN`.
- The last section exports the model to `sentinel_work_final/model_bundle` (+ `.zip`).

## 3. Test the exported model with your webcam
`run_cam_test.bat` / `./run_cam_test.sh` (keys: e enrol, i verify/identify, n next name, r revoke, q quit).
Webcam conditions differ from the benchmarks: tune with `--threshold 0.4` if needed.

Secrets (vault passphrase) live in env vars or `.vault_passphrase`; `cam_vault/master.key` is a test-only key. No liveness detection. InsightFace weights are for non-commercial research use.
