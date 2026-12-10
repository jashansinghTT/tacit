# Card: lead — integrator of the v3 team

Follow `.orchestration/v3/LEAD.md` (the loop) and `PLAN.md`. You merge, decide, schedule the chips, keep
`ACCEPTANCE.md` and `STATUS.md` true, and do the last human pass before each merge (v3 D14).

Start-up state (2026-12-10, written by the planning session):
- `main` = origin/main 82ee28c (TT-Robotics rename, lifecycle docs, OSS readiness) + the v3 plan commit.
- Enabled: core, policy, train, ui, cli. Staged: data (after cli), qa (after core's first merge), docs (after policy and
  train have slices on main).
- Chips: 0-2 core (demo stack running since 01:49Z: vision, speech, gpt-oss; app on :8710 from tacit 2.0.0b2), 3
  policy (GR00T N1.7 hung there). Lend chip 3 to train after policy's first hardware result.
- Not ours (v3 D2): TT Studio, the regencx/oss2x/dxci/rcv tmux teams, apps on :18714 and :8790.
- The team's tt is `~/.local/share/tacit-v2/bin/tt` until cli delivers `~/.local/share/tt-robotics-v3/bin/tt`; then
  switch `env.sh` and tell every card.
