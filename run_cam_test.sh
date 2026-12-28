#!/usr/bin/env bash
cd "$(dirname "$0")"
exec .venv/bin/python live_cam_test.py --bundle sentinel_work_final/model_bundle "$@"
