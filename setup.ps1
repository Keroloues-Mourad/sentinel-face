# One-time setup (Windows): finds/installs Python 3.10-3.12, creates .venv, installs every package, registers the Jupyter kernel.
# No uv needed: only Python + PyPI (pip, with retries for slow/unstable connections).
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

function Fail($m) { Write-Host ""; Write-Host "ERROR: $m" -ForegroundColor Red; exit 1 }
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User") }

$script:PyExe = $null; $script:PyArgs = @()
function Find-Python {
    foreach ($c in @(@("py","-3.11"), @("py","-3.12"), @("py","-3.10"), @("python"), @("python3"))) {
        $exe = $c[0]
        if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
        $extra = @(); if ($c.Count -gt 1) { $extra = @($c[1..($c.Count - 1)]) }
        try {
            $v = & $exe @extra -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
            if ($LASTEXITCODE -eq 0 -and "$v" -match '^3\.(10|11|12)$') { $script:PyExe = $exe; $script:PyArgs = $extra; return $true }
        } catch { }
    }
    return $false
}

Write-Host ">> looking for Python 3.10 - 3.12"
$found = Find-Python
if (-not $found) {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        Write-Host ">> not found -> installing Python 3.11 with winget"
        winget install -e --id Python.Python.3.11 --scope user --accept-package-agreements --accept-source-agreements
        Refresh-Path; $found = Find-Python
    }
}
if (-not $found) {
    Write-Host ">> not found -> downloading the Python 3.11 installer from python.org"
    try {
        $tmp = Join-Path $env:TEMP "python-3.11.9-amd64.exe"
        Invoke-WebRequest "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe" -OutFile $tmp -UseBasicParsing
        Start-Process $tmp -ArgumentList "/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1" -Wait
        Refresh-Path; $found = Find-Python
    } catch { Write-Host "download failed: $($_.Exception.Message)" }
}
if (-not $found) {
    Fail "No usable Python. Install Python 3.11 manually from https://www.python.org/downloads/windows/ (tick 'Add python.exe to PATH'), then run .\setup.bat again."
}
Write-Host (">> using: " + $script:PyExe + " " + ($script:PyArgs -join " "))

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host ">> creating .venv"
    & $script:PyExe @($script:PyArgs) -m venv .venv
    if ($LASTEXITCODE -ne 0) { Fail "could not create the virtual environment" }
}
$Py = (Resolve-Path ".venv\Scripts\python.exe").Path
$pipOpts = @("--retries", "10", "--timeout", "120", "--disable-pip-version-check")

Write-Host ">> upgrading pip"
& $Py -m pip install @pipOpts --upgrade pip
if ($LASTEXITCODE -ne 0) { Fail "pip upgrade failed (check your internet connection / proxy)" }

Write-Host ">> installing packages (requirements.txt) - this can take several minutes"
& $Py -m pip install @pipOpts -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Package install failed. Common causes:" -ForegroundColor Yellow
    Write-Host "  - unstable internet: just run .\setup.bat again (already downloaded files are kept in pip's cache)"
    Write-Host "  - 'insightface' failed to build: install 'Microsoft C++ Build Tools' (Desktop development with C++), then run .\setup.bat again"
    exit 1
}

$gpu = $false
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) { nvidia-smi -L *> $null; if ($LASTEXITCODE -eq 0) { $gpu = $true } }
& $Py -m pip uninstall -y onnxruntime onnxruntime-gpu *> $null
if ($gpu) {
    Write-Host ">> NVIDIA GPU found -> onnxruntime-gpu (needs CUDA 12 + cuDNN 9; falls back to CPU if missing)"
    & $Py -m pip install @pipOpts onnxruntime-gpu
} else {
    Write-Host ">> no GPU -> onnxruntime (CPU)"
    & $Py -m pip install @pipOpts onnxruntime
}
if ($LASTEXITCODE -ne 0) { Fail "onnxruntime install failed" }

Write-Host ">> registering Jupyter kernel 'Sentinel Face (.venv)'"
& $Py -m ipykernel install --user --name sentinel-face --display-name "Sentinel Face (.venv)"

Write-Host ">> verifying"
& $Py -c "import onnxruntime as o, insightface, pqcrypto, cv2, numpy, pandas, sklearn, datasets, kagglehub; print('OK | onnxruntime', o.__version__, o.get_available_providers(), '| insightface', insightface.__version__, '| numpy', numpy.__version__)"
if ($LASTEXITCODE -ne 0) { Fail "verification failed - see the message above" }
Write-Host ""
Write-Host "Done. Start with .\run_jupyter.bat  (kernel: Sentinel Face (.venv))" -ForegroundColor Green