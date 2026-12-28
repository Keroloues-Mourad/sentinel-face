@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe live_cam_test.py --bundle sentinel_work_final\model_bundle %*
