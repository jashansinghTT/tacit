# qa's final pass on the release v2.1.0b1 (1e4a07f), 23:38-23:50 UTC

Release: local tag `v2.1.0b1` → 1e4a07f (main 2e3d9d5 + web/dist). The team's tt: `tt 1.3.1`, `tt robotics --version` =
`tt-robotics 2.1.0b1 (1e4a07f)`. Every step from a fresh `bash -l` + `source ~/tacit/.orchestration/v3/env.sh`, the
inbox re-read before real-API steps. qa's own helpers: app on :8760 (main 2e3d9d5 + its web build, scratch home), CPU
reference policy server on :8769 (no chip). Run per `evidence/qa/final-pass-plan.md` (approved 23:17Z).

## A. Read-only (23:38-23:41)

| Step | Result | File |
|---|---|---|
| Version and help | 2.1.0b1 (1e4a07f); `--help`: Run, Train, Integrate, Simulate, Adapt, Reference app, 14 verbs | `A1-version-help.txt` |
| tests/e2e/v3 through `tt robotics` | **48 passed**, 3 opt-in skipped (owner, QA_LOAD x2), 46 s | `A2-tests-e2e-v3.txt`, `runs/` |
| web/e2e/v3 on :8760, light + dark | **24/24** | `qa-final-v3.txt`, `web-e2e-v3-results.json` |
| web/e2e/v2 read-only specs on the reference app :8711 | **84 passed, 10 skipped** (real data / opt-in), 0 failed | `qa-final-v2.txt`, `web-e2e-v2-results.json` |
| F15 through tt | `spec --recorded DIR` → `→ tt robotics check --recorded DIR`, which exits 0 | `A4-f15.txt` |
| F16 | `demo setup`: "save it as /home/…/data/samples/raw/pixabay_371474.mp4, then run tt robotics demo setup again" | `A4-f16.txt` |

## B. The chips 0-2 window (23:41-23:50; every card told before and after; D29/D31)

| Step | Result | Row |
|---|---|---|
| demo home `demo down` | app stopped, llm/speech/vision deploy down; docker only X-VLA; chips 0-2 only the telemetry watcher | |
| F9: `serve --stack reference --dry-run` from a brand-new home, vision absent | "vision: this home has no co-host build; using …/demo-home/build/cohost-vision/tt_kernel_manifest.json (image …f4c68ec51343)"; would start vision, speech, llm; nothing started | **F9 closed** |
| `serve --stack policy-perception --dry-run` | start vision, reuse policy (X-VLA "reused on port 20000, not 21030"), nothing started | 674 dry run |
| `serve --stack reference --port 1234` | "--port cannot be used with --stack … Nothing was started", exit 2 | |
| `serve --stack fault.yaml` (core's fault file: llm with an unknown vLLM flag) | exit 1 in ~12 s, one card "llm did not come up", "tt-model stopped what this run started"; docker only X-VLA | **674.3** |
| `serve --stack fault.yaml --keep-going` | exit 1, vision kept on chip 0, llm stopped | **674.3** |
| `stop --stack fault.yaml` | vision stopped, chips 0-2 free | |
| `time serve --stack reference` (cold, fresh home) | **3m 42s, exit 0**, "every instance answers (8 models; started: vision, speech, llm)" | **674.2, 676.2** |
| `status --stack reference --json` | vision/speech/llm `running`, chips 0/1/2, ports 21000/21010/21020, `started_by_stack: true` | 674.4 |
| `time stop --stack reference` | **7.0 s, exit 0**; docker: none of the stack's, X-VLA kept; chips 0-2 free | **674.5, 677.3** |
| restore: demo home `demo up` | 3m 12s, exit 0, chips 0-2 ready, app on :8711 (2.1.0b1), `/` serves the UI | |

## Verdicts

```
VERIFICATION REPORT (release v2.1.0b1, 1e4a07f)
Build:     PASS  (the release installs through tt; web/dist in the tag serves the UI on :8711)
Tests:     PASS  (tests/e2e/v3 48/48 run + 3 opt-in; web/e2e/v3 24/24; web/e2e/v2 read-only 84/84 run + 10 skipped)
Security:  PASS  (no secrets or home paths in qa's diff; nothing served or stopped outside the lead's windows)
Target:    VERIFIED on the QuietBox 2: the cold stack rows 674.2/674.3/674.5/676.2/677.3 on what ships, F9 closed
Overall:   SHIP (qa)
```

browser-qa: Models, Model (Overview/Spec/Check/Bench/Sim), Train, Datasets, Runs on :8760 and the reference app's pages
on :8711 — 0 console errors, axe WCAG 2.2 AA clean light and dark on every page the suites open. **Verdict: SHIP.**

## Noticed (nits, none blocking)

- `serve --stack … --keep-going` says "llm did not come up and were stopped" (singular instance, plural verb) (core).
- `stacks.md` runs `tt robotics serve --stack fault.yaml` without showing the file or saying how to make one; qa used
  core's `evidence/core/fault.yaml` (docs).
- Each home builds its own vision co-host image tag on its first `demo up` (seen earlier); with F9's fix a home without
  a build reuses another home's, so this now happens only on `demo up`, not on `serve --stack`.
