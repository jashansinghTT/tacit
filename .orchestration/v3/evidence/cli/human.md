# cli human pass (v3 D14), 2026-12-10 19:13–19:15 UTC

Who and how: the cli card, using what it built exactly as a person on this box would. Each command ran in a **fresh
login shell with a clean environment** (`env -i HOME USER TERM … bash -l -c 'source
~/tacit/.orchestration/v3/env.sh; …'`, the team's documented setup, which puts the integration tt first on PATH),
nothing else exported. Scripts: `human-pass.sh` and `human-pass-2.sh`; full transcripts: `human-transcript.txt` and
`human-transcript-2.txt` (next to this file).

The tt under test: `~/.local/share/tt-robotics-v3/bin/tt` = tt-cli integration `c915da0` = branch
`jashan/tt-robotics` at `0a811a1` + #139 (`jashan/cohost-bundles`) + a local supplement that installs TT-Robotics
from release commit `1053624` (`integration-22bdfb6`, TT-Robotics main `22bdfb6` with core's slices 1-2). The
real data dir (`~/.local/share/tenstorrent`), where TT-Robotics had never been installed by this tt.

## Definition of done (task.md merge gate) and what happened

| Point | Command (fresh `bash -l`) | What it showed | Result |
|---|---|---|---|
| The integration tt is the one on PATH | `command -v tt; tt --version` | `/home/jashan/.local/share/tt-robotics-v3/bin/tt`, `tt 1.3.1`, exit 0 | PASS |
| `tt --help` lists `robotics` in Workloads | `tt --help` | Workloads panel: `serve`, `robotics  Robot policies on Tenstorrent: serve, check, bench, train, simulate (TT-Robotics).`, `agent`, `launch`; exit 0 | PASS |
| Before first use, TT-Robotics is not installed | `tt self tools` | `tt-robotics │ uv-tool │ 105362483348c78… │ — │ missing`; `tt-model … installed` at d121c509 | PASS |
| A first-use install | `time tt robotics --help` | `○ Installing TT-Robotics for its first use (once per version, about 2 GB on disk)…`, `✓ 80 packages installed`, then the help; `real 0m0.967s` (the wheels were already in the uv cache from the staging proof; the cold install on this box's ~180 KB/s link took 2971 s, staging.txt) | PASS |
| `tt robotics --help` is TT-Robotics' own help | same | `Usage: tt robotics [OPTIONS] COMMAND [ARGS]...`, "Robot policies on Tenstorrent: serve them on this box's chips, check and benchmark them, train, simulate.", panels **Run** (`list`, `serve`, `logs`) and **Reference app** (`demo`, `ui`): core's layout as merged so far; exit 0 | PASS |
| After the install, nothing more is installed | `tt robotics --version`; `tt self tools` | `tt-robotics 2.0.0b2 (1053624)`, exit 0, no install line; `tt-robotics … 105362483348c78… │ 105362483348c78… │ installed` | PASS |
| A forwarded verb | `tt robotics list` | ` ✓ tt's model catalog  17 robotics models for p300x2`, the table (6 curated policies and 4 perception models `✓ verified`, the Hub's unverified robotics bundles, the speech co-host), `→ Serve one: tt robotics serve MODEL`; exit 0. TT-Robotics read `tt model list --include-unverified --json --hw p300x2` through the tt that called it (`TT_ROBOTICS_TT`) | PASS |
| `--json` passes through, stdout is JSON | `tt robotics list --json \| jq '.models \| length'` | `17` (stderr carries the progress line only) | PASS |
| `--help` after a verb is TT-Robotics' | `tt robotics serve --help` | `Usage: tt robotics serve [OPTIONS] {MODEL}` and its own flags (`--device-id`, `--yes`, `--dry-run`, `--detach`, `--offline`, `--json`) | PASS |
| Exit codes pass through | `tt robotics --version` → 0; `tt robotics no-such-verb` → TT-Robotics' usage error `No such command 'no-such-verb'.` and **2**; `tt robotics status --json` → 2 (`status` is not merged in TT-Robotics yet, see below) | as TT-Robotics returns them | PASS |
| `pipeline_tag` in `tt model list --json` (v3 D18) | `tt model list --community --json --hw p300x2 \| jq -r '.models[] \| select(.pipeline_tag=="robotics") \| .name'` | GR00T-N1.5/N1.6/N1.7-3B-p150, RLDX-1-PT-IMG-p150, RLDX-1-PT-p150, xvla-base-p150; exit 0 | PASS |
| tt's own commands still work | `tt serve --help` | its usage and options, exit 0 | PASS |

## Found while using it (none are the forwarder's; for the lead and core)

1. `tt robotics status`: "No such command 'status'. Did you mean 'task'?" (exit 2). Core has not merged `status` yet
   (CONTRACT 1 lists it under Run); the hidden v2 alias is also absent. Core's slice.
2. Bare `tt robotics` prints TT-Robotics' help but exits **2** (Typer 0.29 / click 8.5's no-args-is-help), while tt's
   own groups exit 0 when called bare (`tt`, `tt model`, `tt device`: 0). tt passes the code through untouched (D1);
   the fix, if wanted, is in TT-Robotics' CLI entry (core).
3. Every `tt robotics …` here prints `tt-robotics: reading the old state directory /home/jashan/.tacit; move it with
   mv … when nothing uses it` on stderr: TT-Robotics' legacy-home notice on this box (core's; harmless for `--json`
   stdout).

## Not covered here, and why

- `tt model check` handing over to `tt robotics check` (683.4): not requested by core/lead yet (task.md: only if
  TT-Robotics needs it); `check` is not merged in TT-Robotics yet either.
- Serving a model through `tt robotics serve`: core's verb and core's chips (v3 D2); the forwarder's part (arguments,
  environment, exit code) is shown above and in the tests.
