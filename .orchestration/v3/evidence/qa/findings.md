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
