#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Put the SPDX header on every first-party code file that lacks one.

    python scripts/add_spdx_headers.py            # add the header where it is missing
    python scripts/add_spdx_headers.py --check    # list the files that lack it, exit 1 if any

Python and shell files get `#` comments, TypeScript and JavaScript `//`, CSS a block comment. A first line that
starts with `#!` stays first. Records (`.orchestration/`, `deploy/team/`), vendored code (`sim/third_party/`) and
generated or binary paths are left alone; data files (JSON, TOML, YAML, Markdown) carry no header.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

LICENSE_ID = "Apache-2.0"
COPYRIGHT = "2025-2026 Tenstorrent USA, Inc."
HASH = {".py", ".sh"}
SLASH = {".ts", ".tsx", ".js", ".mjs", ".cjs"}
BLOCK = {".css"}
SKIP_PREFIXES = (".orchestration/", "deploy/team/", "sim/third_party/", "docs/media/", "web/public/", "web/dist/")
ROOT = Path(__file__).resolve().parents[1]


def first_party_files() -> list[str]:
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, text=True, check=True).stdout
    return [f for f in out.split("\0") if f and Path(f).suffix in HASH | SLASH | BLOCK and not f.startswith(SKIP_PREFIXES)]


def header_lines(suffix: str) -> list[str]:
    ident, text = f"SPDX-License-Identifier: {LICENSE_ID}", f"SPDX-FileCopyrightText: {COPYRIGHT}"
    if suffix in HASH:
        return [f"# {ident}", f"# {text}"]
    if suffix in SLASH:
        return [f"// {ident}", f"// {text}"]
    return [f"/* {ident} */", f"/* {text} */"]


def has_header(text: str) -> bool:
    return "SPDX-License-Identifier:" in "\n".join(text.splitlines()[:6])


def with_header(text: str, suffix: str) -> str:
    lines = text.split("\n")
    head = header_lines(suffix)
    shebang = [lines.pop(0)] if lines and lines[0].startswith("#!") else []
    rest = lines
    gap = [""] if rest and rest[0].strip() else []
    return "\n".join([*shebang, *head, *gap, *rest])


def main(argv: list[str]) -> int:
    missing = []
    for f in first_party_files():
        path = ROOT / f
        text = path.read_text(encoding="utf-8")
        if has_header(text):
            continue
        missing.append(f)
        if "--check" not in argv:
            path.write_text(with_header(text, path.suffix), encoding="utf-8")
    if "--check" in argv:
        print("\n".join(missing))
        return 1 if missing else 0
    print(f"headers added to {len(missing)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
