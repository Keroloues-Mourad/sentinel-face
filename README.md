<h1 align="center"><img src="./docs/sentinel-face.png" width="100%" alt="Sentinel Face — Cancellable face templates. Two heatmaps show one synthetic embedding at enrolment and after reissue."></h1>

<p align="center">
  <img alt="Python 3.11 recommended" src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white">
  <img alt="JupyterLab" src="https://img.shields.io/badge/JupyterLab-25354A?style=flat-square&amp;logo=jupyter&amp;logoColor=F37726">
  <img alt="InsightFace buffalo_l" src="https://img.shields.io/badge/InsightFace-buffalo__l-087E83?style=flat-square">
  <img alt="ONNX Runtime on CPU or CUDA" src="https://img.shields.io/badge/ONNX_Runtime-CPU_%2F_CUDA-345A8A?style=flat-square">
</p>

<p align="center">
  <a href="#how-it-works">How it works</a> &nbsp;·&nbsp;
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="#webcam-demo">Webcam demo</a> &nbsp;·&nbsp;
  <a href="#benchmarks">Benchmarks</a> &nbsp;·&nbsp;
  <a href="./Cancellable_Face_Templates_LOCAL.ipynb">Notebook</a> &nbsp;·&nbsp;
  <a href="./cancellable_summary.csv">Results CSV</a>
</p>

**What happens if a face template leaks?** With Sentinel Face, you can revoke the stored template and issue a new one for the same person. The webcam demo shows how similar the two templates are and lets you verify the person against the replacement.

The research notebook measures how this transformation affects matching across **LFW, Celebrity, PINS and CASIA-WebFace**. It also compares projection sizes and tests whether different versions of a template can be linked.

## How it works

```mermaid
flowchart LR
    A["Face image"] --> B["ArcFace · 512 values"]
    B --> C["Keyed projection"]
    C -->|Enrol| D[("Template vault")]
    C -->|Probe| E["Cosine score"]
    D -->|Stored template| E
```

1. **Extract.** For camera images, SCRFD locates the face and its landmarks. ArcFace-R50 converts the aligned crop into a normalized vector of 512 numbers.
2. **Enrol.** The [template transform](./sentinel_face_identity.py) uses a secret key, identity, salt and version to generate an orthogonal projection. The webcam demo stores the projected template in an encrypted vault using ML-KEM-768 and AES-256-GCM.
3. **Match.** Verification compares a face with one claimed identity. Identification tries each enrolled identity and returns **Unknown** if the best score falls below the threshold.

A full-size orthogonal projection preserves cosine similarity when both vectors use the same transformation. Reissuing a template changes the salt and version, giving the same face a different stored representation.

## Quick start

Run the commands from the repository root. The setup scripts create `.venv`, install the [dependencies](./requirements.txt) and register the **Sentinel Face (.venv)** kernel. Python 3.11 is recommended. A CPU is sufficient.

**Windows · PowerShell**

```powershell
.\setup.bat
.\run_jupyter.bat
```

**Linux and macOS · Bash**

```bash
bash setup.sh
bash run_jupyter.sh
```

If your copy has Windows line endings, first run `perl -pi -e 's/\r$//' setup.sh run_jupyter.sh run_cam_test.sh` to convert the three scripts to LF.

### Build the model bundle

> [!IMPORTANT]
> Section 0 writes `sentinel_face_identity.py` from an embedded copy. Section 8 replaces the local results CSV, and section 9 rebuilds the bundle directory. Save any edits before running those cells.

1. Open the [notebook](./Cancellable_Face_Templates_LOCAL.ipynb) with **Sentinel Face (.venv)**. Leave `RUN_SELFTEST = False` for the walkthrough.
2. For a first run with real images, change the existing dataset selection in section 2 to `DATASETS = ["lfw"]`. Keep `FORCE_RERUN = False` to reuse cached results. The first run needs internet access for the images and model weights.
3. Run sections **0–4** in order. Check that `lfw` appears in the ready list and that section 4 completes. For the webcam demo, jump to **section 9** and run the export cells through **9d**. With the source images available, look for `BUNDLE SELF-CHECK PASSED` in **9c**.

<details>
<summary><strong>Generated files and optional self-test</strong></summary>

To test the pipeline without downloading datasets, run section 0 with `RUN_SELFTEST = True` and stop after the self-test. It recreates `sentinel_selftest/` with synthetic data. The following outputs come from the LFW walkthrough.

| Generated output | Contents |
| --- | --- |
| `sentinel_work_lfw/results/` | Verification and identification reports for the first run |
| `sentinel_work_final/model_bundle/` | ONNX weights, thresholds, configuration and manifest used by the demo |
| `sentinel_work_final/sentinel_face_identity_model_bundle.zip` | Portable copy of the exported bundle |

</details>

<details>
<summary><strong>Run all four datasets and generate the research plots</strong></summary>

Keep the original dataset list and run sections 0–9 in order. Check the ready and skipped lists in section 2 before interpreting the summary.

| Dataset | Input | Access | Target FAR |
| --- | --- | --- | ---: |
| LFW | Photographs | Built-in download | 0.10% |
| Celebrity | Photographs | Hugging Face · `ares1123/celebrity_dataset` | 0.10% |
| PINS | Photographs | Kaggle · `hereisburak/pins-face-recognition` | 0.10% |
| CASIA-WebFace | Aligned 112 × 112 crops | Kaggle · `debarghamitraroy/casia-webface` | 0.01% |

For uncached Kaggle datasets, configure `~/.kaggle/kaggle.json` or set `KAGGLE_USERNAME` and `KAGGLE_KEY` before starting Jupyter. The Celebrity loader can use `HF_TOKEN`.

Section 5 saves plots under `sentinel_work_<dataset>/results/graphs/`. Section 6 compares orthogonal and Gaussian projections from 64 to 512 dimensions. Section 7 exercises the vault and section 8 writes the summary.

</details>

## Webcam demo

After exporting the bundle, run the launcher for your platform. The [repository camera script](./live_cam_test.py) starts in identification mode and can label multiple faces in one frame.

| Windows PowerShell | Linux or macOS |
| --- | --- |
| `.\run_cam_test.bat` | `bash run_cam_test.sh` |

Choose a vault passphrase when prompted, or set `SENTINEL_VAULT_PASSPHRASE` before launch. Keep only the person enrolling in view. Press <kbd>e</kbd>, type a name in the terminal, then look at the camera while it captures up to five frames.

| Key | Action |
| :---: | --- |
| <kbd>e</kbd> | Enrol the largest visible face |
| <kbd>i</kbd> | Switch between identification (1:N) and verification (1:1) |
| <kbd>n</kbd> | Select the next enrolled name |
| <kbd>r</kbd> | Replace the selected template using a fresh capture and increment its version |
| <kbd>v</kbd> | Toggle spoken greetings when the optional `pyttsx3` package is installed |
| <kbd>q</kbd> | Close the camera and lock the vault |

**Try a reissue.** Switch to verification, confirm the selected name and check for `ACCEPT`. Press <kbd>r</kbd> with the same person in view. Check the new version and old-to-new cosine score, then verify again.

<details>
<summary><strong>Camera and setup troubleshooting</strong></summary>

- **No picture** — Append `--list` to the launcher to probe camera indices 0–5. Use a working index with `--camera 1`, adjusting the number as needed.
- **Slow video** — Try `--every 8` to process fewer frames. Use `--device cpu` to check the CPU path.
- **Missing model card** — Confirm that section 9 created `sentinel_work_final/model_bundle/model_card.json` under the repository root.
- **Windows build error** — If InsightFace fails to compile, install Microsoft C++ Build Tools with the Desktop development with C++ workload and rerun setup.

</details>

## Benchmarks

The [saved verification results](./cancellable_summary.csv) compare three matching scenarios. Calibration and testing use different identities. **Equal error rate (EER)** is the error rate where false accepts and false rejects balance. Lower is better.

| Dataset | Original EER | Stolen-token EER | Own-token EER |
| --- | ---: | ---: | ---: |
| LFW | 0.127% | 0.127% | 0.101% |
| Celebrity | 0.199% | 0.250% | 0.234% |
| PINS | 0.267% | 0.267% | 0.043% |
| CASIA-WebFace | 8.145% | 8.145% | 7.318% |

**Stolen token** means the impostor probe uses the claimed identity’s transformation. **Own token** means it uses an independent transformation. The webcam matcher applies each candidate’s transformation to the probe, so the stolen-token column is the closer comparison for its scoring logic.

On PINS, the EER fell from **0.267% to 0.043%** with an independent token. On Celebrity, it rose from **0.199% to 0.234%**. These are offline verification results. Webcam identification searches a gallery under different capture conditions.

<details>
<summary><strong>Own-token results and error rates at the calibrated thresholds</strong></summary>

| Dataset | ROC AUC | False accept rate | False reject rate |
| --- | ---: | ---: | ---: |
| LFW | 0.99975 | 0.112% | 0.087% |
| Celebrity | 0.99820 | 0.083% | 0.268% |
| PINS | 0.99938 | 0.106% | 0.075% |
| CASIA-WebFace | 0.96048 | 0.006% | 9.606% |

ROC AUC summarizes performance across thresholds. The two error rates use a threshold selected on the calibration identities and held fixed for testing. The measured false accept rate can therefore differ from its calibration target.

</details>

## Privacy and limitations

> [!WARNING]
> The webcam demo has no liveness or presentation attack detection. Use it for research with consenting participants. Keep it separate from access-control decisions.

- The demo keeps its test key in `cam_vault/master.key` beside the vault. Keep `cam_vault/`, `.vault_passphrase` and credentials private.
- The notebook caches face embeddings and images in `sentinel_work_*/`. Review saved notebook outputs for identifiable images and private paths before publishing.
- Camera conditions can change the error rates. Evaluate thresholds on representative local data. Check the dataset terms and the non-commercial research restrictions on the pretrained InsightFace weights before reuse.
