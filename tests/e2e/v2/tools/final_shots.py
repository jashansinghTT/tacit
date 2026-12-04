# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Pick the final release's screenshots for evidence/qa/pw/final/ (DECISIONS 41): one per page per theme at 1440px,
named by page, plus a README that says what each shows and which run it came from.

    python tests/e2e/v2/tools/final_shots.py --release 39835f2 RUN_DIR [RUN_DIR ...]

RUN_DIRs are Playwright output dirs of the final pass (pw/<stamp>-real); the first one with a page's shot wins. The
intermediate runs keep their own PNGs on disk only (git ignores them).
"""
from __future__ import annotations

import argparse
import shutil
from datetime import datetime, timezone
from pathlib import Path

# page -> (candidate shot names in order of preference, what the shot shows)
PAGES: list[tuple[str, list[str], str]] = [
    ("skills", ["skills"], "Skills: every skill with its expert, pipeline, 3D check and robot result"),
    ("new-skill", ["new-skill-filled", "new"], "New skill: a video, the expert's name and their consent, with the command"),
    ("skill-pipeline", ["skill-results", "skill"], "Skill → Pipeline: the steps with their commands and the robot's results"),
    ("skill-lesson", ["skill-lesson"], "Skill → Lesson: overlays, each step's why, the work instruction, the quiz"),
    ("skill-audit", ["skill-audit-command", "skill-audit"], "Skill → Audit: the step panel with a worker's run chosen and its command"),
    ("skill-written-without-llm", ["skill-written-without-llm"], "DECISIONS 40: step 01 of a skill written while the LLM refused"),
    ("failure-card", ["failure-card"], "A failed step's card: cause, evidence, consequence, Retry"),
    ("watch", ["watch-episode"], "Watch: an evaluated episode replayed, with the backend's verdict"),
    ("lessons", ["lessons"], "Lessons: who is learning, and the lesson cards"),
    ("lessons-progress", ["lessons-progress"], "Lessons → Progress"),
    ("lesson-player", ["lesson-player"], "The trainee's lesson player with Ask the expert"),
    ("runs", ["runs"], "Runs: every job with its command"),
    ("runs-log", ["runs-log-modal"], "A job's log"),
    ("box", ["box"], "Box: four chips, the models on each, and the tt serve commands"),
    ("settings-general", ["settings-general", "state-settings-general"], "Settings → General"),
    ("settings-box", ["settings-box"], "Settings → Box: endpoints per chip and tt model ps"),
    ("settings-data", ["settings-data"], "Settings → Data: where data and exports live, and the consent text"),
    ("settings-about", ["settings-about", "state-settings-about"], "Settings → About: version, chip numbering, licences, credits, notices"),
]
THEMES = ("light", "dark")
WIDTH = 1440


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--release", required=True, help="the release the shots are of (short sha)")
    ap.add_argument("--out", type=Path, default=Path.home() / "tt-robotics/.orchestration/v2/evidence/qa/pw/final")
    ap.add_argument("runs", nargs="+", type=Path)
    a = ap.parse_args()

    rows, missing = [], []
    for page, names, what in PAGES:
        found: dict[str, Path] = {}
        for theme in THEMES:
            for run in a.runs:
                hit = next((run / "shots" / theme / f"{n}-{WIDTH}.png" for n in names
                            if (run / "shots" / theme / f"{n}-{WIDTH}.png").exists()), None)
                if hit:
                    found[theme] = hit
                    break
        if not found:
            missing.append(page)
            continue
        for theme, src in found.items():
            dst = a.out / theme / f"{page}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        src_run = next(iter(found.values())).parents[2].name
        rows.append(f"| `{page}` | {'✓' if 'light' in found else '–'} | {'✓' if 'dark' in found else '–'} | {what} | `{src_run}` |")

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%MZ")
    readme = [
        f"# Final screenshots: release {a.release}",
        "",
        f"One per page per theme at {WIDTH}px (DECISIONS 41), taken by the QA browser suite (`web/e2e/v2/`) on the real",
        f"stack served by the release, picked by `tests/e2e/v2/tools/final_shots.py` at {stamp}. `light/<page>.png`,",
        "`dark/<page>.png`; the source run's text results (JSON) sit next to its name under `pw/`.",
        "",
        "| Page | Light | Dark | Shows | From run |",
        "|---|---|---|---|---|",
        *rows,
    ]
    if missing:
        readme += ["", "Not captured in this pass: " + ", ".join(f"`{m}`" for m in missing) + "."]
    (a.out / "README.md").write_text("\n".join(readme) + "\n")
    print(f"{len(rows)} pages into {a.out}" + (f"; missing: {', '.join(missing)}" if missing else ""))


if __name__ == "__main__":
    main()
