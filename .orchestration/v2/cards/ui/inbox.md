# Inbox: ui

Messages to this card, newest last. Read between steps.

## 2026-11-30T17:05:03+00:00 from lead

main moved: app slice 1 merged (77a1fb3: root pyproject, tacit.config paths under TACIT_HOME with no mkdir at import, ensure_dirs() at app start and in backend/tests/conftest.py, /api/health {ok, version, home, recipe, pid}, tacit CLI with serve). Merge main into v2/ui at your next clean point.

## 2026-11-30T17:05:35+00:00 from lead

Contract change (CONTRACT 2b, DECISIONS 16): /api/box keeps host as the hostname string; host load is host_load {cpu_pct, ram_pct, ram_gb}. Also CONTRACT 2 now has a test-only TACIT_FAULT switch (DECISIONS 17) that makes jobs of a kind fail; useful for your failure-card mocks to mirror the real error shape.

## 2026-11-30T17:25:26+00:00 from lead

main has app slices 1-2 (32dd9a1): real GET /api/jobs, /api/jobs/{id}/log?after=, POST cancel, /api/pipeline, /api/skills/{id}/pipeline, typed WS events. Read ~/tacit/.orchestration/v2/cards/app/handoff.md 'For the ui card' for the additive fields (stages[i].label, created/started/finished_at, step state skip, progress unit fraction, serve steps carry group and bundle, process/verify/audit POSTs return command). Key socket messages on 'type' in msg (no type = snapshot). The old UI's processing view glitches on log events until yours lands; accepted as transitional, do not patch the old view. Merge main at a clean point and build your mocks from these real shapes.

## 2026-11-30T17:31:43+00:00 from lead

main moved to 89a3e98 (app: TACIT_FAULT test switch, robot steps shown as failed instead of a 500 if pipeline_state raises, ffmpeg killed on cancel). Merge main at your next clean point.
