# qa findings (newest last)

Each: where, exact repro, what happened, what was expected, owner. Raw output in `raw/`, screenshots in `shots/`.

## F1 — FIXED 21:15 UTC (lead refreshed the team's tt to main ca88326; all 14 verbs) — the team's `tt robotics` ran a TT-Robotics older than main (cli; 20:42 UTC)

`bash -l`, `source env.sh`, `tt robotics --version` → `tt-robotics 2.0.0b2 (8f43824)` (integration-4b94092, built
19:32 UTC). Main is c8a0965. `tt robotics --help` shows only Run and Reference app; `tt robotics spec --help` →
"No such command 'spec'" (also check, bench, train, sim). `status --json` rows have `bundle: null`. Expected: the
integration tt installs main so a person can use every merged verb through `tt robotics`. Reported to the lead
20:42 UTC. Meanwhile qa runs main's CLI directly (`.venv/bin/tt-robotics`, `TT_ROBOTICS_FRONTEND=tt`).

## F2 — BUG: checking a wrong observation in the browser crashes the Model page (ui; 20:53 UTC)

Main c8a0965 (also ui's review SHA 362babe: same lines). qa's app on :8760 (main's build), X-VLA on chip 3.
`/models/xvla-base-p150?tab=check` → "Your own observation" →
`{"images": {"image": <16x16 grey PNG>}, "state": {"state": [0 x 25]}, "instruction": "pick up the cup"}` →
"Check this observation". The backend does the right thing: job `job_2c5c2df1` failed with the card "Check failed:
3 problem(s) … images.image2: missing camera … images.image3: missing camera … state.state: wrong state width;
expected 8; got 25", "The observation was not sent." But the page goes to the error boundary: "Something went
wrong on this page — Cannot read properties of undefined (reading 'length')" (`shots/model-check-wrong-observation-crash-light.png`).
Cause: a failed command job keeps `result: {}`; `CheckTab.tsx:195` renders `CheckResultView` for any truthy
`job.result` and line 46 reads `r.errors.length`. `BenchTab.tsx:193` and `SimTab.tsx:102` have the same
`job.result && <…ResultView r={job.result} />`, so a failed bench or playback likely blanks the page too.
Expected (683.UI "field errors"): the failure card naming `images.image2`, `images.image3`, `state.state`, and
"nothing was sent". The mock never returns a failed check job with `result: {}`, so the mock suite cannot see it.

## F3 — the Sim tab names a command that does not exist (ui, with train; 20:52 UTC)

`/models/xvla-base-p150?tab=sim` → "Run the loop" → POST `/api/robotics/sim` 501 → the page says "Not in this
build of the app yet. `tt robotics sim xvla-base-p150` runs it from a terminal on the box." That command exits 2:
"Got unexpected extra argument(s) (xvla-base-p150)" (`sim` takes `--checkpoint`/`--env`, no MODEL, on main). The
fallback is `SimTab.tsx:92`. Expected: never show a person a command that fails (v3 D26); say the closed loop with a
served policy is not built yet, and show it only when the CLI has it.

## F4 — nit: the Check tab says /demo and an expected output for X-VLA, which has neither (ui)

Check tab text: "Sends the request the server publishes at /demo and compares the answer with the output it
expects"; after a run: "the server's own /demo request", "Matches /demo: nothing to compare". The notes below say
the adapter made the request and there is no expected output. For a reduced contract, the copy should say so.

## F5 — nits in the Models page (ui)

- Stack descriptions show raw Markdown backticks: "(`tt robotics serve --stack policy-perception`)".
- The header pill and the footer read "0/9 MODELS" (the reference app's nine) while the Running table shows X-VLA
  ready: on the Robotics page the count reads as "nothing runs".
- The endpoint on the Model page is shown as `$ http://127.0.0.1:20000`: a URL with a shell prompt.

## F6 — nits in the terminal (core)

- Help texts keep the docstrings' hard line breaks, so at 80 columns lines break mid-sentence ("the perception models
  the\n reference app uses …", "then\n come the next steps", "after\n MODEL"): `list`, `serve`, others.
- Every command on this box prints `tt-robotics: reading the old state directory /home/jashan/.tacit; move it with
  mv …` on stderr (it says `tt-robotics:` under `tt robotics` too). Expected on a box upgraded from Tacit; noisy here.
- `demo status` says the licences but not "reference app / not a product" (`demo up` and `demo --help` do; 679.5
  holds). Its "degraded: an optional group is not ready" reads as a fault when chip 3 serves X-VLA on purpose.

## F7 — docs: the README has no `tt robotics` (docs, when enabled)

README's Docs and Quick start say `tt-robotics up | down | status`, `tt launch tacit`, `tt-robotics setup &&
tt-robotics up` (old names, still working as aliases). A new user reading the README does not find `tt robotics
list/serve/status`. 687's README table is docs'; noted so it is not missed.

## F8 — outside TT-Robotics: docker says the LLM is unhealthy while it answers (bundle author, through the user)

`docker ps`: `tt-model-gpt-oss-20b-blackhole-fast-p150 Up 19 hours (unhealthy)` (before the cold cycle). The image's
HEALTHCHECK probes `http://127.0.0.1:8000/health`; the stack serves it on 21020 (`tt.model.port` label 21020), so
4405 checks failed with "Connection refused" while `/v1/models` on 21020 answered. `tt robotics status` correctly
says ready ("answers").

## F9 — question: `serve --stack reference` depends on which home built the vision co-host (core; 21:01 UTC, not run by qa)

core's 21:01 message: a restore through `serve --stack reference` "needs TT_ROBOTICS_HOME=…/demo-home for the vision
package's manifest". A person who runs `tt robotics serve --stack reference` from their own home (the default
`~/.tt-robotics`) would then not find the vision co-host that this box already built. If so, the failure card
should say which home has it (or how to build it: `tt robotics demo vision build`). qa checks it when it may serve.

## F10 — 679.6: hard-coded paths left in the showreel code and the vision co-host's docs (core; 21:22 UTC, main f02612b)

`git grep` on main f02612b (tracked files, `.orchestration/` excluded):
- `showreel/lib/browser.mjs:10` `PW = … || '/home/jashan/tacit/web/node_modules/playwright'`, `:14` `DATA = … ||
  '/home/jashan/tacit/data/showreel'`; `showreel/render.mjs:19` `WEB = … || '/home/jashan/tacit/web'`: code defaults
  to this box's user and checkout (env overrides exist). 9e0f717 fixed the scripts, not these.
- `models/cohost-vision/README.md:34-38,154,163` and `tt-model.yaml:9-11,163-166` tell a person to `tt-model serve
  ~/tt-robotics/build/cohost-vision/tt_kernel_manifest.json`, but `build.sh` now writes `<repo>/build/cohost-vision/`
  (or `$TT_ROBOTICS_HOME/build/…` through `demo vision build`): the documented path no longer exists.
- `docs/SPEC.md:32` storage `~/tt-robotics/data/` (the lead already gave docs the `~/tt-robotics` mentions).
- `deploy/team/**` (40 files) hard-codes `~/tacit` and `~/tacit-wt`: the team's own tooling, not the product, but it
  ships in the repository (a 706 question: publish the team tooling or not).
`deploy/stack.sh`, `pull-models.sh` and `stack.yaml` are gone, as the row says. Expected for 679.6: no product code or
product doc names one user's home.

## F11 — nit: a co-host member warming up reads "busy, running a request on the chip" (core; 21:36 UTC, main ca88326)

Read-only `tt robotics status` while train restored the vision co-host (`raw/qa-677-degraded.txt`): 16 s after the
container started, HaMeR, Gaze-LLE and RF-DETR were `starting (not answering yet)` but VGGT was `busy — running a
request on the chip` (the co-host's `device_owner` during its warm-up). 20 s later all four were ready
(`raw/qa-677-vggt-boot.txt`). A member that has not answered since its container started is still starting; "running
a request" tells a person it serves. Suggest: `starting (warming up on the chip)` until the member first answers.
Also seen: S2 Pro and MiniMax Music 3 have role `-` while Whisper (same co-host) is `perception` (before 21:00, on the
older build, all three were `perception`). If text-to-speech and music are deliberately not perception, fine; the
Running table then mixes roles inside one co-host.

## F12 — the demo app left running on :8711 has no web UI (core; 21:53 UTC)

`curl http://127.0.0.1:8711/` → `{"tt_robotics":"2.0.0b2","web":"not built yet: run npm run build in web/"}` (74 bytes);
`/api/*` answers. The process is `~/tacit-wt/v3-core/.venv/bin/python -m tt_robotics.cli demo serve --port 8711`
(`TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home`, up since about 21:01 UTC): core's worktree, where
`web/dist` is not built. The team's tt install (`~/.local/share/tenstorrent/tools/tt-robotics/…/tt_robotics/_web`)
ships the build. So the reference app "at the printed URL" (679.1's end state, and the stack the user finds at the end)
is an API without a page. Found by the v2 browser regression on the real app (21:44 UTC): 19 of the first 19 tests
failed or timed out on `/`, `/skills`, Settings, Runs, Box (`v2-real-20261210T2144Z/lines.txt`); the same specs pass on
the mock (106/106 run, 21:37 UTC). Expected: `tt robotics demo up` through the team's tt leaves an app whose URL shows the
UI. Suggest also: when `demo up`/`demo serve` start an app from a checkout without `web/dist`, say so in one line
instead of printing the URL as if the UI were there.

### F10 re-check (22:10 UTC, main 1db1c69)
Fixed in product code: `showreel/lib/browser.mjs:12,16` and `showreel/render.mjs:19` derive paths from the checkout;
`models/cohost-vision/README.md` and `build.sh` say `<repo>/build/cohost-vision/…`. `git grep '/home/jashan|~/tt-robotics/build'`
on showreel and models/cohost-vision: nothing. Left: `docs/SPEC.md:32` (`~/tt-robotics/data/`, docs card) and
`deploy/team/**` (~/tacit in 40 team-tooling files: the 706 question whether the team tooling ships).
F6 re-check (same time, tt 97113de): help text still breaks mid-sentence at 80 columns (`list --help`, `serve --help`,
the `bench` line of `tt robotics --help`).

## F13 — docs nits for a user without a checkout (docs; 22:38 UTC, main 8136eed)

The guide's main path is the installed `tt robotics` (no repository checkout). Two walkthroughs assume one:
- `datasets.md:57,98,137` validate against `--spec tests/fixtures/policy/GR00T-N1.7-3B-p150`. An installed user has no
  `tests/` directory. Say it is in a checkout (and how to get one), or show `tt robotics check MODEL --record DIR`
  first and use DIR.
- `sim.md:107-114` starts the reference server with `--policy best.pt`, "from the reference app's training", without
  saying where that file is (`<home>/data/skills/<skill>/robot/runs/<run>/best.pt` after `tt robotics demo train`) or
  which command makes one.
Checked so far: first-steps step 1 output matches the box (17 rows, same order, same JSON keys), and docs' help
agreement test passes (backend/tests/test_docs_help.py, 26 passed, 22:35 UTC).

### Fix notes (22:45 UTC)
- F7 fixed on main 8136eed: README leads with the `tt robotics` table and links docs/robotics/GUIDE.md (qa read it).
- F13 fixed on v3/docs 7cd4ef9 (docs, 22:39Z; to the lead for merge): datasets.md saves a spec from a served policy
  first and says the recordings need a checkout; sim.md names where best.pt comes from. qa re-reads it once merged.

## F14 — `tt robotics` during a TT-Robotics reinstall fails instead of waiting (cli; 22:47 UTC)

While the lead rebuilt the team's tt (d2c3517 → 0354739), qa's suite ran `tt robotics logs …`: "Installing TT-Robotics for
its first use … Waiting for another tt command to finish installing tt-robotics…", then `error [TOOL_FAILED] uv (installing
tt-robotics) exited with status 2 … failed to remove directory ~/.local/share/tenstorrent/tools/tt-robotics/lib: Directory
not empty`, exit 5. Logs `~/.local/share/tenstorrent/logs/20261210-22475{0,3,4,5}-uv--installing-tt-robotics.log`: the
22:47:53 call reinstalled the old pin `@d2c3517` while other calls installed the new one. After waiting for another
install, the forwarder should re-check the installed version and use it, not start a second `uv tool install --force`.
Edge case (two terminals right after a tt upgrade), but it exits 5 with a uv error.

## F15 — `spec --recorded DIR` suggests a command that fails (policy; 22:49 UTC)

`tt robotics spec --recorded DIR` ends with `→ tt robotics check recorded:DIR`. Run as shown: "No policy
'recorded:/tmp/qa-687/rec.mifa/rec' is running" (the path lowercased), exit 1, suggesting `tt robotics serve
changh95/GR00T-N1.6-3B-p150`, a bundle that stalls on this box. Expected: `→ tt robotics check --recorded DIR`.

## F16 — nit: `demo up` names the old setup command (core; 22:58 UTC)

`demo up` in a fresh home: "smp_fake skipped (optional): Pixabay answers scripts with a browser check: download it in a
browser and save it as data/samples/raw/pixabay_371474.mp4, then run tt-robotics setup again". The command is
`tt robotics demo setup` (and the path is relative to the home).
- F6 fixed (23:06 UTC, tt 0354739, core slice 8): `list --help`, `serve --help` and the `bench` line of `tt robotics
  --help` wrap whole sentences at 80 columns; `demo status` says "about: the reference app … not a product" and
  "optional not served: gr00t" instead of "degraded".

### Re-checks (23:15-23:17 UTC)
- F15 fixed on main be98b71: with main's tt-robotics (014ccaa) `spec --recorded DIR` ends `→ tt robotics check --recorded
  DIR`, and that command, run as printed, exits 0 (`raw/qa-f15-recheck.txt`). The team's tt (0354739) predates it.
- F14 fixed on tt-cli jashan/tt-robotics 17a08de (read by qa): a `tt robotics` that waited for another tt's install now
  runs what that install produced instead of a second `uv tool install --force`; a test covers same and different
  pins (the lead ran it, 18/18). Not reproduced live (needs two tt builds swapping).
- docs' first-steps gaps fixed on v3/docs e8af852: step 2 says how to free a chip; step 4 shows X-VLA's observation and
  a stdlib snippet. qa ran the snippet exactly as printed: `obs.json` → ✓ on the live X-VLA (30x20, client 106 ms),
  `obs-wrong.json` → ✗ images.image3 and state.state, nothing sent, exit 1 (`raw/qa-687-obs-snippet.txt`).
- F9 preview (23:16 UTC, tt 0354739 has core's 927a549 + c0d91c4): `serve --stack reference --dry-run` from the
  default home and from a brand-new home, with the stack running: "reused, nothing started", exit 0, docker unchanged
  (`raw/qa-f9-dryrun.txt`); the box-wide `~/.cache/tt-robotics/cohost-vision.json` points at the demo home's build.
  The F9 case itself (vision absent, a home that never built it) is checked in the final pass's chips 0-2 window.

### Final pass on v2.1.0b1 (23:38-23:50 UTC; evidence/qa/final/README.md)
- F9 closed: from a brand-new home with vision absent, `serve --stack reference --dry-run` says "this home has no co-host
  build; using …/demo-home/build/cohost-vision/tt_kernel_manifest.json", and the cold `serve --stack reference` from
  that home came up in 3m 42s.
- F15 and F16 confirmed on the release through the team's tt.
- New nits: "llm did not come up and were stopped" (core); stacks.md does not show fault.yaml (docs).
