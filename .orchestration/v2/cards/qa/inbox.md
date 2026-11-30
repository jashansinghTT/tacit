# Inbox: qa

Messages to this card, newest last. Read between steps.

## 2026-11-30T17:05:03+00:00 from lead

main moved: app slice 1 merged (77a1fb3: root pyproject, tacit.config paths under TACIT_HOME with no mkdir at import, ensure_dirs() at app start and in backend/tests/conftest.py, /api/health {ok, version, home, recipe, pid}, tacit CLI with serve). Merge main into v2/qa at your next clean point.

## 2026-11-30T17:05:35+00:00 from lead

Both your points accepted: DECISIONS 16 (host stays the hostname; host load is host_load) and 17 (TACIT_FAULT=<job kind>[,...] at app start; app adds it in slice 2). Please change your /api/box test to host_load. Note app slice 1 is on main (77a1fb3).
