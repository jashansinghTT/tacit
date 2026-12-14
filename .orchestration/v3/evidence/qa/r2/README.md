# qa round 2: U1-U5 as a new user (2026-12-14, 19:42-19:50 UTC), on main 539647b

How: a plain `bash -l`, `source ~/tacit/.orchestration/v3/env.sh` (the team's tt, still TT-Robotics 2.1.0b1 until the
end-of-round rebuild), no `TT_ROBOTICS_*` variable. tt forwards to main's TT-Robotics through `TT_TOOL_BIN_TT_ROBOTICS`
(the lead's instruction). First walk: the forward pointed at qa's checkout venv, whose home is the checkout itself
(`U1-U4-plain.txt`), so it does not show an installed user's home. Second walk: main installed non-editably into a
scratch tool dir (`uv tool install "tt-robotics[robot] @ <worktree>"`, web build inside), which uses `~/.tt-robotics`
like a real install (`U1-U4-installed.txt`). The box's real SSH address is replaced by `<box-ip>` in these files.

| Row | What a new user sees | qa |
|---|---|---|
| U1 | `tt robotics status`: "Reference app: running at http://127.0.0.1:8710"; `demo status`: home `~/.tt-robotics`, app on :8710 (pid of the release app); `home`: "app http://127.0.0.1:8710 · 2.1.0b1 · this home"; `ui`: "already running", starts nothing; no legacy or migrate notice anywhere; one app listening on 8710-8729. From the checkout home, the same commands name the app as "from ~/.tt-robotics, not this home's … `tt robotics ui --replace` replaces it" | PASS on main; confirm on the v2.1.0b2 install |
| U2 | not re-run (`home migrate` moved this box's home once; core's and the lead's evidence) | core's evidence |
| U3 | dry runs: `serve changh95/xvla-base-p150 --device-id 3` → "Chip 3 is held by xvla-base-p150 … Nothing was started → Free chip 3: tt robotics stop xvla-base-p150 → Or let serve pick a free chip"; `serve changh95/GR00T-N1.6-3B-p150` (nothing asked, none free) → every holder with its stop command; `--dry-run --json` carries `preflight` (`reason: no_free_chip`); GET `/serve/preflight` (qa's app on main) `chip_taken`/`no_free_chip`; POST `/serve` (an uncached unverified bundle, yes, offline, chip 3) → 409 `preflight` before any job; docker unchanged throughout | PASS (read-only); R2-F1 nit below |
| U4 | `tt robotics`: running by chip, the web app URL, three commands to try in stage order, "Every command: tt robotics --help", 0.54 s; no `ssh -L` line without `SSH_CONNECTION`, and with one the line uses the server's address from it; `--json` = GET `/first` (keys as CONTRACT 3, no health in `running`); `--help` the full help | PASS |
| U5 | `demo ingest sort.mp4 --title … --expert … --consent` (qa's scratch home and app :8760, so nothing lands in the user's home): ready in 1m 33s on the real models; "Next: tt robotics demo run SKILL --preset quick"; `demo run SKILL --preset quick`: task, dataset, training, evaluation in 1m 25s, exit 0, "Next: tt robotics demo export … · tt robotics demo deploy …"; the long forms (`demo skill ingest`, `demo skill process`) work; a home without `demo setup` fails with a card naming `tt robotics demo setup` and the retry command, and following it works | PASS |
| U6 | Real browser on qa's scratch app of main (ad4eb588 installed non-editably, :8760), light and dark: Serve on GR00T N1.5 (verified, on disk, not serving) opens with "No free chip for changh95/GR00T-N1.5-3B-p150. Nothing starts until one is free.", Chip 0 vision, Chip 1 speech, Chip 2 llm, Chip 3 xvla-base-p150, each with its `tt robotics stop …` and a Stop button; Serve disabled; a holder's Stop opens the Stop dialog on it and Escape closes only that one. Models: "Every chip is in use; stop one to serve another: chip 0: vision Stop · chip 1: speech Stop · chip 2: llm Stop · chip 3: xvla-base-p150 Stop". New here: hidden on this box (X-VLA runs besides the reference stack, `newcomer` false); seen on ui's mock `reference` box (only the reference stack): three numbered commands in stage order above Running, light and dark, no console error (`u6-mock-new-here-*.png`). axe clean in every state | **PASS** on main (`pw/20261214T201826Z-v3`: web/e2e/v3 30/30 incl. 6 U6; shots) |
| U7 | docs/robotics on main (ad4eb588) from a plain `bash -l`, no TT_ROBOTICS_*, the team's tt forwarding to main installed non-editably: every `tt robotics …` the user docs, README and CONTRIBUTING show exists (83 read, the only miss is the prose "the tt robotics guide"; a checker that flags made-up commands, `~/.cache/tt-robotics-qa/scripts/doc_verbs.py`); no `TT_ROBOTICS_HOME` in a step (only in demo.md's reference rows naming the variable). first-steps.md read-only steps as written (`tt robotics`, `list`, the two serve refusals with `--dry-run` added since qa has no window, `spec`, `check`, the obs.json script, `check --observation` ok and wrong, `--print`, `bench`) and demo.md's (`demo status`, `demo open`, `ui`, `home`, `home migrate --dry-run`) print what the docs show, same exit codes (refusals and the wrong observation 1). GUIDE's "Before you start" and README say how to get `tt robotics` until tt-cli ships it; CONTRIBUTING.md:95 now names `demo setup` | **PASS** on main (`U7-walk.txt`); re-walked on v2.1.0b2 with the installed tt in the final pass |
| U8 | backend/tests and tests/contract in qa's worktree, then `git status` and `cache/` | see `U8.txt` |

Tests: `tests/e2e/v3/test_r2_user_flow.py` (e8bebb2) 14 passed through the team's tt on the installed main build; the
whole `tests/e2e/v3` after 77a23b5 (old checks updated for the preflight and the `home` row): see the final record.

## Findings

- **R2-F1 (core, nit)**: `serve changh95/GR00T-N1.6-3B-p150 --device-id 0 --port 20000 --dry-run` with both the chip
  (vision) and the port (X-VLA) taken: the card names only chip 0 and suggests `tt robotics serve
  changh95/GR00T-N1.6-3B-p150 --port 20000`, keeping the taken port, so following it gives a second refusal. Expected:
  name the port's holder too, and leave `--port` out of the suggestion when the port is taken.
  **Fixed on main (d2d0d316), re-checked 20:06Z** through the team's tt forwarding to main installed non-editably:
  "Chip 0 is held by vision, port 20000 by xvla-base-p150", a stop command for each holder, the suggestion without
  `--port`, docker unchanged (R2-F1-recheck.txt).
- Content (reference app, not round 2): processing `sort.mp4` printed "Find the steps: 6 steps; objects: clock" and
  then "1 steps" (2 the second time) in the ready skill; "1 steps" is also a plural slip.
- U7 notes, not findings: the version line has no `(commit)` from a working-tree install (the release has it; checked on
  the tag); bench sent 50 queries back to back to X-VLA (6 s), check four single requests.
- Piping `--help` into `head` makes the CLI exit 1 (a broken pipe); harmless.
