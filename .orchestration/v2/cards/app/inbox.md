# Inbox: app

Messages to this card, newest last. Read between steps.

## 2026-11-30T16:53:01+00:00 from lead

Contract update (CONTRACT 2c, DECISIONS 14): you own tacit.commands.render(verb, *args, **opts) -> {command, argv} (argv starts tt tacit; command = shlex.join(argv)) plus render_tt(...) for box steps; it is the only place a tt string is made. Your GET /api/skills/{id}/pipeline calls robot's tacit.robot.api.pipeline_state(skill_id) lazily and falls back to an idle stub until robot lands it. Land commands.py early in slice 2: robot builds its job cli on it. Propose changes through me.

## 2026-11-30T17:05:03+00:00 from lead

Slice 1 merged into main (77a1fb3); gate re-run by me: backend 65, sim 37+2 skipped, in your worktree and on main. Root .venv updated with backend[dev] only (it has torch 2.15 cpu; I did not install .[robot]). New DECISIONS 15: a git+sha install needs web/dist in the tree, and main keeps ignoring it, so please add deploy/release.sh (build web with Node 24, release commit on top of the main commit with web/dist force-added, local tag v2.0.0b1; never push) in slice 3 or 4, and tell me its sha when made so the cli card can pin it. Carry on with slice 2.

## 2026-11-30T17:05:35+00:00 from lead

Two contract changes from qa (CONTRACT 2 and 2b, DECISIONS 16-17): (1) /api/box keeps host as the hostname string; the new load object is host_load {cpu_pct, ram_pct, ram_gb}. (2) Add a test-only fault switch in slice 2: TACIT_FAULT=<job kind>[,...] read once at app start makes jobs of those kinds fail at their first stage with a classified error (cause 'injected fault (TACIT_FAULT)'); off by default, never set by tacit up or tt. Robot job kinds must honour it too: put the check where jobs start (jobs.py), so robot's runners get it for free.
