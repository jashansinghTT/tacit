# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""On the box (DEVSTACK-680.3): a chip run's container cannot open a chip it was not given.

Runs only with `TT_ROBOTICS_BOX_CHIP=<n>`, a chip lent to whoever runs it, and an installed tool (`train --setup`):
the trainer's own `docker run` (container.argv) starts a probe instead of the driver. The probe lists
/dev/tenstorrent and tries to open every other chip of the box; it never opens the chip it was given, so nothing on
any chip is touched (v3 D17)."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tt_robotics.robotics import chips
from tt_robotics.robotics.train import container, tool

CHIP = os.environ.get("TT_ROBOTICS_BOX_CHIP")
pytestmark = pytest.mark.skipif(not CHIP, reason="needs TT_ROBOTICS_BOX_CHIP=<a chip lent to this run> and the real box")

PROBE = """
import json, os, sys
others = json.loads(sys.argv[1])
seen = sorted(os.listdir("/dev/tenstorrent")) if os.path.isdir("/dev/tenstorrent") else []
tries = {}
for n in others:
    try:
        os.close(os.open(f"/dev/tenstorrent/{n}", os.O_RDWR))
        tries[n] = "opened"
    except OSError as e:
        tries[n] = type(e).__name__
print(json.dumps({"seen": seen, "tries": tries, "uid": os.getuid()}))
"""


def test_a_chip_run_sees_only_its_chip_and_cannot_open_another(tmp_path):
    chip = int(CHIP)
    held = chips.holders()
    assert held.get(chip) is None, f"chip {chip} is not free: {held.get(chip)}"
    # the suite's conftest moves TT_ROBOTICS_HOME to a scratch directory: use the checkout's installed tool
    t = tool.Tool(Path(os.environ.get("TT_ROBOTICS_BOX_TOOL") or Path(__file__).resolve().parents[2] / "tools" / "tt_rsl_rl"))
    assert t.python.exists(), f"install the tool first (tt-robotics train --setup): no {t.python}"
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "probe.py").write_text(PROBE)
    out = tmp_path / "out"
    out.mkdir()
    (t.root / "cache" / f"chips-{chip}").mkdir(parents=True, exist_ok=True)
    others = [c for c in chips.chip_ids() if c != chip]
    with chips.claim([chip], "test_train_box isolation probe"):
        argv = container.argv(f"tr_probe-{os.getpid()}", [chip], t, out, pkg / "probe.py", json.dumps(others))
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    got = json.loads(p.stdout.strip().splitlines()[-1])
    assert got["seen"] == [str(chip)]                                   # /dev/tenstorrent lists only the run's chip
    assert got["tries"] == {str(c): "FileNotFoundError" for c in others}  # every other chip: no such node to open
    assert got["uid"] == os.getuid()
    Path(tmp_path / "probe.json").write_text(json.dumps(got))
