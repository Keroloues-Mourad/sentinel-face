@echo off
cd /d "%~dp0"
set PYTHONNOUSERSITE=1
".venv\Scripts\python.exe" -m jupyterlab Cancellable_Face_Templates_LOCAL.ipynb
pause