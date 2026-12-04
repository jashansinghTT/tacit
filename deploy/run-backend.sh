#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

# Run the TT-Robotics backend (serves the API and the built web app on 127.0.0.1:8710).
set -euo pipefail
cd "$HOME/tt-robotics"
export MUJOCO_GL="${MUJOCO_GL:-egl}"
exec "$HOME/tt-robotics/.venv/bin/uvicorn" tt_robotics.app:app --app-dir "$HOME/tt-robotics/backend" \
  --host "${TT_ROBOTICS_HOST:-127.0.0.1}" --port "${TT_ROBOTICS_PORT:-8710}" --ws-max-size 16777216 --timeout-graceful-shutdown 5 --timeout-keep-alive 30 --log-level info
