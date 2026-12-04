#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

# Keep the lead heartbeat fresh for as long as the interactive lead's Claude process lives.
pid="$1"; hb="$HOME/tt-robotics/.orchestration/heartbeat"
while kill -0 "$pid" 2>/dev/null; do date -Is > "$hb"; sleep 240; done
