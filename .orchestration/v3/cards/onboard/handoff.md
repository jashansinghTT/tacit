# Handoff: onboard, slice 2 (after core's one home; U4, U5, D44)

Branch `v3/onboard` at **324777b**: main 15b5f50 (core round 2) plus one commit. Merge that SHA. Slice 1 (c8bb2d0) is
on main since cc010f6.

| Commit | What |
|---|---|
| 324777b | The first screen names another home's app in status's own words (`stack.not_this_home`, with `tt robotics ui --replace`) instead of a bare "(home …)", and keeps the ssh line over SSH whenever an app answers (lead 19:25Z); an old `~/.tacit` beside an installed run's home is named on line 2 with `tt robotics home` (D44), and `--json`/GET /first carry it as `old_home` (new key) plus `commands.home`; the screen no longer prints home_notice's stderr line (it says it itself); the app.json fallback for the app's home goes (core's status always gives it) |

## Gate

- Suites on 324777b with the worktree's `.venv`: backend 647 passed, 1 skipped; contract 99 passed; tree clean.
  Report: `evidence/onboard/verification-loop.md` (slice 2 section).
- Human pass, no `TT_ROBOTICS_*` variable, over SSH and without: `evidence/onboard/slice2-human.md` (raw `s2-human.txt`):
  first screen, `--json`, `ui`, `demo up` (already running; nothing started), `demo ingest` + `demo run SKILL --preset
  quick` on the app at :8710, `demo open`.

## For ui (CONTRACT 3 `/first`)

GET /api/robotics/first gains `old_home` (absolute path or null) and `commands.home`; `app` now carries core's `home`
and `this_home`, and `app.command` is `tt robotics ui --replace` when the app that answers is another home's.

## Card state after this slice

U4 and U5 are done from this card's side. What is left for others: docs (U7) has the notes in its inbox; ui shows
`try` on Models from GET /first; qa's U-row walk.

## Card done (2026-12-14 19:48 UTC)

Both slices are on main: slice 1 = c8bb2d0 (merge cc010f6), slice 2 = 324777b (merge 6a25f22), each merged exactly as
reviewed after the lead's gate and pass. v3/onboard is fast-forwarded to main 6a25f22 and clean.

| Task item | Where it stands |
|---|---|
| 1. First screen (U4, D40) | Done: what runs by chip, the app (another home's named with `ui --replace`), the `ssh -L` line over SSH whenever an app answers, three commands to try, `--json` = GET /api/robotics/first, `--help` unchanged, ~0.5-0.7 s, no chip node opened; `ui`, `demo open`, `demo up` end with the same address line; D44 old-home line. Evidence: U4-U5-human.md, slice2-human.md |
| 2. Short verbs (U5, D41) | Done: `demo ingest VIDEO` = `demo skill ingest`; a ready skill's Next names `demo run SKILL --preset quick`; `demo up` names `demo ingest <sample>`; the renderer and the web mock write `demo ingest`; long forms unchanged. Used on the real app with no variable (slice2-human.md) |
| 3. Tests, docs test green, docs told | Done: tests/test_first_screen.py (23), the short-verb tests, the grammar test; test_docs_help green with one demo.md row (D44); the docs card has the list of docs to update in its inbox |

Left for others, as assigned: docs (U7) rewrites the walkthroughs from its inbox notes; ui shows `try` from GET /first on
Models and updates Skills.tsx's static example; qa updates `web/e2e/v2/new-skill.qa.ts:26` and walks U4/U5.

One nit outside this card's task, not fixed: the line before the Next line prints `· 1 steps ·` for a one-step skill
(`_skill_ready` in cli/verbs.py, pre-existing); a one-word plural fix if the lead wants it.
