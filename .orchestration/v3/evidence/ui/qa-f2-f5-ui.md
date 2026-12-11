# qa F2-F5 (evidence/qa/findings.md): fixed in ui, checked on the real API

Main's backend on :8740 (main `7c14c34` then), my web build of `v3/ui` with the fixes; `qa-f2-f5-ui-real.mjs`,
2026-12-10 21:12:27-21:12:32 UTC. Read-only for X-VLA: the wrong observation is refused before it is sent.

| Finding | Fix | On the real API |
|---|---|---|
| F2: a wrong observation on the Check tab crashed the Model page (a failed job keeps `result: {}`) | `6fd0f2f`: Check, Bench, Sim and Train's run and playback render a result only when it has the result's shape; the tabs list a failed job's detail lines (`JobProblems`); the mock check fails as the box does (policy's card, `result: {}`), and `model.spec.ts` fails without the guard (checked by putting the old line back) | `/models/xvla-base-p150?tab=check`, an observation with no cameras and a 25-wide state: the card "Check failed: 4 problem(s) with xvla-base-p150 … The observation was not sent."; "What is wrong": `images.image`, `images.image2`, `images.image3` missing camera, `state.state: wrong state width; expected 8; got 25`; the page stays, no error boundary (`683-ui-real-field-errors-light.png`) |
| F3: the Sim tab named `tt robotics sim xvla-base-p150`, which exits 2 | `6fd0f2f`: with no command from the API it says "A closed loop with a served policy is not in this build yet. Today `tt robotics sim --checkpoint RUN` plays a checkpoint trained on the Train page."; a mock switch answers as main does (501) and a test holds it | that line, after main's 501 (`685-ui-real-sim-unbuilt-light.png`) |
| F4: the Check tab promised /demo and an expected output for X-VLA | `6fd0f2f`: for a reduced contract: "This server publishes no /demo: the adapter builds a request …. There is no expected output to compare with."; after a run "a request the adapter built" and "Expected output: none published" | that text on X-VLA's Check tab |
| F5: raw backticks in stack descriptions | `0077bb4`: backticked commands in the mono face | the Stacks cards (`step3-ui-real-stacks-light.png`) |
| F5: "0/9 MODELS" in the header and footer on the Robotics pages | `cded7e3`: on Models, a model, Train and Datasets the header pill and its menu, and the footer, count what `tt robotics status` runs (answering of running); the reference app's pages keep the box count | header "7/9 RUNNING" on Train (core's cycle was bringing the LLM up), "CHECKING BOX" then the box count on `/runs` |
| F5: the endpoint shown as `$ http://…` | `cded7e3`: `CommandBlock prompt={false}` for a URL | `http://127.0.0.1:20000`, no `$` |

Console errors on that run: only the browser's line for main's expected 501.
