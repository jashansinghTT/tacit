# Handoff: app, qa's content fixes, one run job (DECISIONS 29), the ingest preview (DECISIONS 32)

Branch `v2/app` at `f93d5bc`, 5 commits on main `b39e93c`:

```
f93d5bc Document the run job, run_all, the ingest preview and skill content
24faa89 Preview New skill as the ingest of a recorded file (DECISIONS 32)
d65eb9f Run a skill's remaining steps as one job (DECISIONS 29)
cc89ab0 Steer the writer by the title, merge repeats and name objects
59476dd Render train's DAgger flags in step previews
```

## What it gives
- **qa's Done-3 content fixes (cc89ab0):** the user's title is the writer's task goal (placeholders and file names
  ignored); a run of repetitions is written as one step that says how many and what changes; every step has its own
  why (a one-call rewrite of shared whys, kept only if distinct, then `merge_repeats` merges consecutive repetitions
  that still share one: "Insert flower (5×)"); objects are named from the goal and the scene for steps, SOP and
  robot program, with `skill.object_names` {detector label: name}; a check/inspect goal gets `skill.checks` (what to
  look for, what passes), used by the SOP's "Check your work". merge_groups no longer splits a written step that
  covers several actions (practice and audit work on time spans).
- **DECISIONS 29 (d65eb9f):** `POST /api/skills/{id}/run {preset, from}` → `{job_id, command}`: one `run` job
  (`cli` = `tt tacit run <skill> --preset P [--from S]`) whose stages are skill, task, dataset, train, eval; each
  step is its own child job started in process through the step's own route; stages carry the child's `job_id` and
  `cli`; the run's log carries the children's lines. Failure card names the step and resumes with `--from`; cancel
  propagates to the running child; 409 busy / not_ready. `tacit run` is now a client (upload a video, start, follow;
  gains `--from`, `--detach`). The skill step of `/api/skills/{id}/pipeline` carries `run_all {command, argv, run}`
  with `from` = the first step not done.
- **DECISIONS 32 (24faa89):** preview key `ingest` (sample path from setup, upload file name, live → null + note).
- **DECISIONS 28 (59476dd):** train --dagger, --dagger-episodes, --dagger-steps in GRAMMAR; the grammar test
  xfails them strictly, so it fails (and the PENDING set goes) the moment robot M2's verbs land.
- **Docs (f93d5bc):** API.md: skill content, the run job and run_all, the ingest preview, tacit run's flags.

## Gate evidence (evidence/app/content-run-ingest.md)
- backend **187 passed**; tests/contract + sim **194 passed, 4 skipped, 3 xfailed**; ruff clean on changed modules.

## Not done yet
- The content fixes on the **real models** (vase, jars): the cli card holds all four chips and no other card runs
  real-model work until your all-clear. I run it then (scratch app on :18711, read-only calls) and add the evidence;
  if the writer needs prompt tuning after it, that is a small follow-up commit.
- A real CPU run of the run job with the quick preset (MuJoCo): held while the load average is ~50 on 16 cores
  during cli's window.
- Release: after this merges (deploy/release.sh on then-current main).
- `v2/app-layout27` (593434d) still exists: the permission guard refused `git branch -D`; please delete it or allow it.
