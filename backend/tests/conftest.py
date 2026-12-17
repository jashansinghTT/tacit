# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Point the backend at a throwaway data dir before anything imports tt_robotics.config."""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="tt-robotics-test-"))
os.environ["TT_ROBOTICS_HOME"] = str(_TMP / "home")
os.environ["TT_ROBOTICS_DATA"] = str(_TMP)
os.environ["TT_ROBOTICS_SEED"] = "0"
os.environ["XDG_CACHE_HOME"] = str(_TMP / "xdg-cache")   # tt-model's install index (catalog.tt_model_index): never the box's
os.environ["HF_HOME"] = str(_TMP / "hf")                  # the preflight's Hub check reads a token: never the user's
for _var in ("HF_TOKEN", "HF_TOKEN_PATH"):
    os.environ.pop(_var, None)
# MediaPipe model files are large; reuse the real ones.
_real_models = Path(__file__).resolve().parents[2] / "data" / "models"
(_TMP / "models").mkdir(parents=True, exist_ok=True)
for f in _real_models.glob("*.task"):
    dst = _TMP / "models" / f.name
    if not dst.exists():
        os.symlink(f, dst)

from tt_robotics import config  # noqa: E402  (after the environment above)

config.ensure_dirs()  # the app makes these when it starts; some fixtures write samples before that

FIXTURES = Path(__file__).parent / "fixtures"


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    shutil.rmtree(_TMP, ignore_errors=True)


import pytest  # noqa: E402


class FreeBox:
    """The serve preflight's reads on a box where every chip and port is free (tests never read the real chips)."""

    def __init__(self, ids=(0, 1, 2, 3), held=None, rows=(), containers=(), open_ports=(), listeners=None, catalog=None,
                 hub=None):
        self.ids, self.held = list(ids), dict(held or {})
        self._rows, self._containers, self.open_ports = list(rows), list(containers), set(open_ports)
        self.listeners = dict(listeners or {})
        self.catalog, self.hub = (set(catalog) if catalog is not None else None), dict(hub or {})

    def chips(self):
        return self.ids, self.held

    def rows(self):
        return self._rows

    def containers(self):
        return self._containers

    def port_open(self, port):
        return port in self.open_ports

    def listener(self, port):
        return self.listeners.get(port)

    def catalog_ids(self, model):
        """tt's catalog ids for this box; None (the default) is a catalog that cannot be read: no name is refused."""
        return self.catalog

    def on_hub(self, model):
        return self.hub.get(model)


@pytest.fixture(autouse=True)
def _preflight_reads_no_real_box(monkeypatch):
    """`serve`'s preflight (v3 D39) reads chips, docker and ports: a free fake box, and no `tt serve --dry-run` for the
    plan (it would also be one more call in a fake tt's argv log). A test that needs a busy box sets its own."""
    from tt_robotics.robotics import serving
    monkeypatch.setattr(serving, "_Box", FreeBox)
    monkeypatch.setattr(serving, "plan", lambda model, **kw: {})
