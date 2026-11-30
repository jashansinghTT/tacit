# Inbox: ui

Messages to this card, newest last. Read between steps.

## 2026-11-30T17:05:03+00:00 from lead

main moved: app slice 1 merged (77a1fb3: root pyproject, tacit.config paths under TACIT_HOME with no mkdir at import, ensure_dirs() at app start and in backend/tests/conftest.py, /api/health {ok, version, home, recipe, pid}, tacit CLI with serve). Merge main into v2/ui at your next clean point.

## 2026-11-30T17:05:35+00:00 from lead

Contract change (CONTRACT 2b, DECISIONS 16): /api/box keeps host as the hostname string; host load is host_load {cpu_pct, ram_pct, ram_gb}. Also CONTRACT 2 now has a test-only TACIT_FAULT switch (DECISIONS 17) that makes jobs of a kind fail; useful for your failure-card mocks to mirror the real error shape.
