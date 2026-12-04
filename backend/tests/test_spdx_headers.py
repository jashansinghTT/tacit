# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Every first-party code file carries the SPDX header (the organisation's rule; scripts/add_spdx_headers.py adds it)."""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _tool():
    spec = importlib.util.spec_from_file_location("add_spdx_headers", REPO / "scripts" / "add_spdx_headers.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_every_first_party_code_file_has_the_spdx_header():
    tool = _tool()
    missing = [f for f in tool.first_party_files() if not tool.has_header((REPO / f).read_text(encoding="utf-8"))]
    assert not missing, f"no SPDX header (run python scripts/add_spdx_headers.py): {missing[:10]}"


def test_the_header_goes_after_a_shebang_and_before_a_docstring():
    tool = _tool()
    assert tool.with_header("#!/usr/bin/env python3\n\"\"\"Doc.\"\"\"\n", ".py").split("\n")[:5] == [
        "#!/usr/bin/env python3", "# SPDX-License-Identifier: Apache-2.0",
        "# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.", "", '"""Doc."""']
    assert tool.with_header("import x from 'y'\n", ".ts").startswith("// SPDX-License-Identifier: Apache-2.0\n// SPDX-FileCopyrightText")
    assert tool.with_header("body {}\n", ".css").startswith("/* SPDX-License-Identifier: Apache-2.0 */")
    assert tool.has_header(tool.with_header("x = 1\n", ".py")) and not tool.has_header("x = 1\n")


def test_the_check_mode_exits_non_zero_for_a_missing_header(tmp_path):
    # a throwaway repository with one headless file
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "add_spdx_headers.py").write_text((REPO / "scripts" / "add_spdx_headers.py").read_text())
    (tmp_path / "a.py").write_text("x = 1\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    p = subprocess.run([sys.executable, str(tmp_path / "scripts" / "add_spdx_headers.py"), "--check"], capture_output=True, text=True)
    assert p.returncode == 1 and "a.py" in p.stdout
