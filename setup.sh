#!/usr/bin/env bash
# One-time setup: installs Python 3.11 (via uv) + every package into ./.venv and registers the Jupyter kernel.
set -euo pipefail
cd "$(dirname "$0")"
PYV="${PYV:-3.11}"

if ! command -v uv >/dev/null 2>&1; then
  echo ">> installing uv (fast Python/package manager)"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

echo ">> installing Python $PYV and creating .venv"
uv python install "$PYV"
uv venv --python "$PYV" --allow-existing .venv
PY=".venv/bin/python"

echo ">> installing packages (requirements.txt)"
uv pip install --python "$PY" -r requirements.txt

if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
  echo ">> NVIDIA GPU found -> onnxruntime-gpu (needs CUDA 12 + cuDNN 9; falls back to CPU if missing)"
  uv pip uninstall --python "$PY" onnxruntime >/dev/null 2>&1 || true
  uv pip install --python "$PY" onnxruntime-gpu
else
  echo ">> no GPU -> onnxruntime (CPU)"
  uv pip install --python "$PY" onnxruntime
fi

echo ">> registering Jupyter kernel 'Sentinel Face (.venv)'"
"$PY" -m ipykernel install --user --name sentinel-face --display-name "Sentinel Face (.venv)"

echo ">> verifying"
"$PY" -c "import onnxruntime as o, insightface, pqcrypto, cv2, numpy, pandas, sklearn, datasets, kagglehub; print('OK | onnxruntime', o.__version__, o.get_available_providers(), '| insightface', insightface.__version__, '| numpy', numpy.__version__)"
echo
echo "Done. Start with ./run_jupyter.sh  (kernel: Sentinel Face (.venv))"
