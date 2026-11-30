# Handoff: app, qa fixes, docs, a recipe-driven backend (ready for DECISIONS 27)

Branch `v2/app` at `9cec6e7`, 11 commits on main `37c3ff6`:

```
9cec6e7 Read the vision group's chip from the recipe in the vision build test
48c2cd9 Read GR00T's and vision's chips from the recipe in the box tests
fc3cb3e Name each model's chip from the recipe in stages and step texts
0faf3f6 Let the recipe test hold for any layout of the default recipe
4865ba1 Take model URLs, chips and ports from the active recipe
f3d5b34 Document the tacit command line and the failure card's cited log line
f8bb072 Rewrite the quick start for tt launch tacit and the tacit command
f7a0729 Add ONNX and MCAP to the robot extra
3cc48d1 Print tacit logs on stdout so it can be redirected
f8255f5 Cite the job's own log line as a failure's evidence; keep tracebacks aside
24c5c22 Render deploy --port in step previews
```

Plus, **not on v2/app**: `v2/app-layout27` at `593434d` = v2/app + one commit "Put GR00T on chip 0 and vision on
chip 3 in the default recipe" (default.toml, regenerated tests/contract/*.json, contract test expectations, overview
box layout). Merge it after v2/app if the placement test passes (or tell me and I merge it, test, and release).

## What it gives
- **DECISIONS 28:** deploy --port in commands.GRAMMAR (the other robot flags landed in 87ad4ed).
- **qa's findings:** a failure card's evidence cites the job's own log line (`log line 14: ModelUnavailable: …`,
  `log_line`), the traceback goes to `data/jobs/<id>.traceback.txt` (`traceback_path`) and the app's log, not the job
  log (so the CLI no longer prints it before the card); multi-line text becomes several log lines; `tacit logs` writes
  the log to stdout (`> file` works, --follow too); the root `robot` extra gains onnx, onnxruntime, mcap,
  mcap-ros2-support (deploy and MCAP export from an installed Tacit; sim in the root env 118 passed, was 106).
- **Recipe-driven backend:** model URLs, chips, ports, the LLM model id, co-host status ports and the app bind come
  from the active recipe (run/state.json, else default; cached, ~30 us), not deploy/stack.yaml; stage labels
  (`HaMeR@0`…), the skill step's text and runs_on, and the music intro's chip come from it too. So a layout change is
  a recipe change only; tests read chips from the recipe.
- **Docs:** README and OVERVIEW quick start (tt launch tacit / tt tacit …, and tacit setup / vision build / up /
  status / down from a checkout, TACIT_HOME, optional GR00T, the dev loop); docs/API.md gains the CONTRACT 4 section
  (verbs, app lookup, stdout/stderr, exit codes) and the card's log_line/traceback_path.
- **Release** on 37c3ff6 sent earlier: v2.0.0b1 = bde41724264e4cb08714a13b7c14a7419c35d730.

## Gate evidence
- backend **174 passed**; tests/contract **46 passed**; sim **118 passed, 4 skipped** (worktree .venv with .[robot]).
- On v2/app-layout27: backend 174, contract 46 (with the layout's expectations and regenerated JSON).

## Not done (for the lead)
- qa's Done-3 content findings (repeated identical whys, the title not steering the writer, detector vocabulary
  "item"/"cup") are writer/perception quality work in backend/pipeline; I can take them next if you want.
- README intro and OVERVIEW's "What it does" still describe the Skill Exchange (cut in v2); product wording is
  yours or ui's to decide.
