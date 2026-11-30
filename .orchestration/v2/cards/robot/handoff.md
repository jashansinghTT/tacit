# Handoff: robot, the redeploy port race (lead 23:34Z)

Branch `v2/robot` at `f4f35bd`, one commit on main ba46631, clean worktree.

**qa on 3bdf2bc** (evidence/qa/RESULTS.md, redeploy row): `tt tacit deploy tr_9364d3de` twice; the second stopped
our own server, then said "port 21031 is in use by something Tacit did not start", though the port was free soon
after.

**Cause.** `deploy._alive` counts the old server as gone once `/proc/<pid>/cmdline` no longer names
`tacit_sim.serve`. An exiting process drops its command line before the kernel closes its sockets, so with the app
niced under load the listening socket outlived the check and `start` saw a busy port.

**Fix** (`backend/tacit/robot/deploy.py`). When the port is busy and our own recorded deployment (running or just
stopped) was on that port, `start` waits up to 15 s (`RELEASE_TIMEOUT_S`) for the port to be released before
calling it foreign. A port Tacit never used is still refused at once. After a SIGKILL, `_terminate` also waits (up to
2 s) for the process to go.

**Tests** (`backend/tests/test_robot_v2.py`): `test_redeploy_waits_for_its_own_server_to_let_go_of_the_port` (a
stand-in old server whose socket outlives its process by 2 s) fails with qa's exact message without the fix and
passes with it; `test_a_port_tacit_never_used_is_still_refused_at_once` (refused in under 2 s).

**Gates** (this worktree, niced; backend and contract as separate calls): backend 224 passed + 1 skipped (robot
extra), 220 passed + 5 skipped without onnx/onnxruntime/mcap_ros2/pyzmq; sim own locked project 172 passed + 6
skipped; contract 83 passed.
