# Status: core

State: done
Updated: 2026-12-10 23:57 UTC

## Works

- **Done (lead 22:34Z, 22:38Z, 23:21Z, 23:55Z): nothing else is open for core.** qa's final pass on v2.1.0b1 says
  SHIP (lead 23:55Z). On main: slices 1-8, d499c51 and 5ec6f45. The lead merged slice 8 at 22:34Z as
  3fc2592 (= f867498, qa F6), gated with docs: backend 584/1, contract 96, test_docs_help 26.
- The last review, `v3/core` d499c51 (c0d91c4 + d499c51, for train: a restore serves the co-host only from a build
  of the image that ran; every served or built co-host is noted by image), was merged into main at 22:38Z as 1c1ccfa,
  gated with docs' nit: backend 585/1, contract 96. The lead checked from a scratch home that the exact lookup finds
  the demo home's build. handoff.md is kept.
- Re-open (lead 23:14Z), qa F16: `v3/core` **5ec6f45** (on main e60a79d), merged by the lead at 23:21Z as 2624f38 (exactly). A hand-saved sample now names its
  full path and `tt robotics demo setup` (as typed), and a test parses the printed command. Full suites: backend 591
  passed / 1 skipped, contract 96. Human check: `f16-human.txt`. handoff.md has a note for it.
- Acceptance for core's tickets: 674.1-674.6, 675.1-675.UI, 676.1-676.UI, 677.1-677.UI, 679.1-679.3, 679.5 and
  679.6 PASS. 679.4 is qa's walk of docs' pages; 706.2 is release (cli/lead, the push is the user's); 706.3's README
  part is docs'.
- On the box: the demo stack (vision chip 0, speech chip 1, gpt-oss chip 2) runs from
  ~/.local/share/tt-robotics-v3/demo-home on the release (2.1.0b1), with the reference app on :8711, as qa brought it
  back at 23:50Z. The running co-host build (f4c68ec51343) is noted in ~/.cache/tt-robotics/cohost-vision.json.

## Next

1. Nothing assigned: no change on main before DONE (lead 23:55Z). qa's nit for core ("llm did not come up and were
   stopped", a plural verb for one instance under `--keep-going`) is a follow-up (D36, STATUS, 674 note). The lead
   amended D36 at 23:57Z: the verb is tt-model-manager's follow-up (d121c50 `src/tt_kernel/cli.py:2853`); core keeps
   quoting tt-model's error, no reword before DONE. Stay done.
2. qa's chips 0-2 window is over (22:54-23:04Z): demo.md from a fresh home, then `demo up` again from the demo home
   (4m 12s). My read-only check at 23:04:40Z: the demo home's stack is ready (vision, speech, llm), the app is on
   :8711 (the team's tt 0354739), and X-VLA on chip 3 is untouched. The running vision image is
   tt-model/cohost-vision:f4c68ec51343, which the per-user note records as the demo home's latest build (23:00:29Z).
   The note also holds 636db399fab6 and d84e142e1b80 (the fresh home's build), so a restore finds the exact build.
   I had told qa both builds would get the same tag; they did not, and I corrected that.
3. qa's final pass, part B is over (the lead's chips 0-2 window, 23:41-23:50Z, release v2.1.0b1). qa served the demo
   stack again from the demo home (`demo up`, 3m 12s). My read-only check at 23:51:05Z (`tt robotics demo status` in
   the demo home, docker ps): tt-robotics 2.1.0b1 (1e4a07f); vision, speech and llm ready on chips 0, 1 and 2; 8 of 9
   models answering ("optional not served: gr00t", because X-VLA holds chip 3); the app answers 200 on :8711; the
   vision container runs f4c68ec51343, the same build as before the window. X-VLA on chip 3 is untouched (up about an
   hour). No window is open on core's chips.

## Blockers

None.

## For the lead

- D36 (settled 23:57Z): the plural verb is tt-model's (d121c50 `src/tt_kernel/cli.py:2853`, raised whatever the
  count); the follow-up is tt-model-manager's. Core's card keeps quoting it.
- The demo home's next `demo up` or `demo vision build` rebuilds the vision image (~1 min): build.sh and the co-host
  docs, which are part of the image's inputs, changed after the running build (636db399fab6). The running stack is
  not touched by that.
- The docs card fixes the docs that still name `~/tt-robotics` (lead, 21:21Z).

## Needs the user

- tt-cli: `tt model list`/`tt serve` probe with tt-smi without a timeout (draft in `tickets/tt-cli-smi-timeout.md`).
- tt-cohost's owner: a co-host can wedge under bursts of concurrent requests (`evidence/core/vision-cohost-hang.md`).
- The gpt-oss bundle's author / tt-model packaging: the image's docker healthcheck probes :8000 while tt serves it on
  the instance's port, so docker says "unhealthy" while it serves (`evidence/core/finding-gptoss-healthcheck.md`).
