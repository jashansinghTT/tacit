# Status: core

State: done
Updated: 2026-12-14 19:58 UTC

## Works

- **Reopen (lead 19:48Z) merged**: the lead merged exactly 65b2e2d9 as d2d0d316 at 19:58Z (main+65b2e2d9: backend
  653/1, contract 99, tree clean; qa's case from a fresh bash -l names both holders). It was: `b671a027` a taken requested
  chip is refused naming the requested port's holder too, each with its stop command, and the "let serve pick"
  command drops a taken port (qa 19:45Z); `65b2e2d9` "1 step" for a one-step skill (onboard). backend 653 / 1,
  contract 99, tree unchanged by the suites; dry runs on the box at 19:54Z (`evidence/core/r2/qa-followup.txt`).
- Round 1 done (v2.1.0b1). **Round 2 merged**: the lead merged exactly fd67d98 as 15b5f50 (19:32Z; main+fd67d98:
  backend 646/1, contract 99) and removed ~/tacit/cache/.
- Follow-up (lead 19:32Z) **merged**: the lead merged exactly c57c82b as 4b3e7c2 at 19:41Z (main+c57c82b: backend
  647/1, contract 99, tree clean). It was: the preflight's error actions are
  failures.action() dicts (`{label: "Free chip 0", kind: "command", command: "tt robotics stop vision"}`; a holder
  TT-Robotics must not stop is a "note" without a command) in the preflight document and in serve --json's error, so
  a serve job's card carries the command; the CLI prints the same lines. backend 647 passed / 1 skipped, contract 99,
  tree unchanged by the suites; real check at 19:37Z (`evidence/core/r2/actions-followup.txt`).
- Step 1, one home (U1, U2; 9ff6f1c, 47825b0): `~/.tt-robotics` is the only default home; `home`, `home migrate`;
  status / demo status / ui / demo up name a TT-Robotics app of another home and never start a second; `ui
  --replace` stops only such an app process. Human pass: `evidence/core/r2/U1-U2-human.md`.
- Step 2, this box (D38), 19:01-19:05Z: the release app on :8710 from `~/.tt-robotics` (pid 941394); :8711 free;
  `~/.tacit-backup-20261214T190420Z` and the demo home kept; skillrow 9 = 5 + 4, jobrow 31 = 22 + 9, user 9. I read
  the lead's 19:01:36Z guards only after starting (covered afterwards in the evidence) and slipped once (migrate
  from the checkout copied into the repo; undone; fixed in 47825b0).
- Step 3, serve preflight (U3, D39, D42, D43; 9bdb2bd, fd67d98): CLI, --dry-run, --json, POST /serve 409
  `preflight`, GET /api/robotics/serve/preflight. Chip 3 at 19:21-19:22Z: the refusals while X-VLA held it, then
  `tt robotics stop xvla-base-p150` and v3/core's `serve changh95/xvla-base-p150 --yes`: preflight picked chip 3 /
  port 20000, tt serve got what was typed, ready in 22.3 s, left serving. Human pass: `U3-U8-human.md`.
- U8 (06ada53): the contract fixtures are compared, not rewritten.

## Next

1. Nothing assigned (lead 19:58Z: done). X-VLA keeps serving on chip 3 (docs quotes the preflight run); I do not
   touch it.

## Blockers

None.

## For the lead

- Chips: core holds chip 3 (D42); X-VLA serves there again (since 19:22:19Z).

## Needs the user

- (from round 1, still open) tt-cli's tt-smi probe without a timeout; tt-cohost wedge under bursts; gpt-oss's
  docker healthcheck on :8000.
