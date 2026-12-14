# docs round 2 (U7): every user doc from a plain shell

Branch `v3/docs`, main 15b5f50 then 6a25f22 (onboard slice 2) merged; merged to main as 9ff9093 and 77d8ca4 (SHAs after D48's rewrite). Runs from `bash -l` on the box, through the team's tt (`tt robotics`), with main's
build until the end-of-round rebuild (`TT_TOOL_BIN_TT_ROBOTICS=~/tacit-wt/v3-docs/.venv/bin/tt-robotics`, lead 19:32Z)
and `TT_ROBOTICS_HOME=~/.tt-robotics` (the installed default: a checkout build would use the checkout as its home).
Read-only throughout: no stop, no non-dry serve, no `demo down`, no `ui --replace`; one `demo up` behind a guard (below).

| File | What |
|---|---|
| `r2-read.sh` / `.txt` (19:34Z) | Every new output with the checkout's own home: shows the "another home's app" lines (`home`, `status`, `demo status`, `ui`) that demo.md quotes |
| `r2-installed.sh` / `.txt` (19:34Z) | The same as an installed user (home `~/.tt-robotics`): first screen, `home`, `home migrate --dry-run`, `status`, `demo status`, `demo open`, `ui`, the preflight dry-run refusals |
| `r2-refusal.sh` / `.txt` (19:36Z) | `tt robotics serve changh95/xvla-base-p150 --device-id 3` for real: refused, exit 1, `docker ps` unchanged (lead 19:35Z: no window needed) |
| `r2-walk.sh` / `.txt` (19:42Z) | Every command the changed docs show, re-run after the edits; all match. `WALK_PLAIN=1` re-runs it with nothing set after the rebuild |
| `r2-slice2.sh` / `.txt` (19:48Z) | The first screen after onboard slice 2: unchanged for the installed home; a checkout's home gets the other-home line with `ui --replace` |
| `r2-walk-2.txt` (19:49Z) | The walk again on the merged build: the same apart from times, commit, uptimes and `--json`'s new `old_home` key |
| `r2-demo-up.sh` / `.txt` (19:53Z) | Lead 19:52Z (D47): `demo status` first; the guard checked vision, speech and llm ready in `demo status --json`, then `tt robotics demo up` once: started nothing (containers and the app's pid unchanged), ended with the ssh -L line and `Next: tt robotics demo ingest …/vase.mp4`; demo.md quotes it |
| `r2-walk-plain.txt`, `r2-demo-up-plain.txt` (20:28Z) | After the rebuild (team tt runs v2.1.0b2), `WALK_PLAIN=1`: no variable (`TT_ROBOTICS_ vars: 0`), no override. The walk equals the override run apart from version, commit, times, pids and uptimes; the guard saw vision, speech and llm ready and `demo up` started nothing (containers and app pid unchanged), ending with the ssh -L and `Next:` lines as demo.md quotes. Scrubbed by the scripts: 0 host names or addresses |
| `suite-backend.txt`, `suite-contract.txt` | The suites on the branch head before the merge (06ae211 then; 9ff9093's docs) |

Quoted from core (lead 19:35Z, "tt robotics forwards unchanged"): `evidence/core/r2/chip3.txt` 19:21:51Z `tt robotics
stop xvla-base-p150` and 19:21:55Z the serve whose preflight picked chip 3 and port 20000 (ready in 22.3 s). Its
next-step lines read `tt-robotics …` there because core ran the binary directly; through `tt robotics` they read
`tt robotics …` (`cli/common.py` `prog()`), which is how first-steps.md shows them.

D48: no evidence file carries the box's host name or an address: `scrub.py` writes `<box>` for them (it reads
the values at run time and holds none); every `r2-*.sh` pipes its own output through it, and the files above
were scrubbed with it at 20:18 UTC (also round 1's `w2-run-read.txt` and `pass/w2-run-read.txt`, a Docker-bridge
address in uvicorn's log).

In the docs, the real user and address in an `ssh -L` line read `you@192.0.2.10` (RFC 5737), `/home/<user>` reads
`/home/you`, and a checkout reads `~/tt-robotics`.

Changed docs: README.md, docs/robotics/GUIDE.md, first-steps.md, demo.md, run.md, docs/DEMO.md, docs/OVERVIEW.md,
docs/LIFECYCLE.md; backend/tests/test_docs_help.py (a backticked flag in output). After the end-of-round rebuild: `WALK_PLAIN=1 bash -l r2-walk.sh` as verification only (lead 19:52Z, D47).

Verification after the rebuild (D47): the user docs differ from v2.1.0b2's output only in quoted version and commit strings (`2.1.0b1 (15b5f50)` in GUIDE.md:32, first-steps.md:19, demo.md:69/103/142/151); a follow-up, not a re-cut.
