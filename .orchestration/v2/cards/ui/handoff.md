# Handoff: ui, slice 5 (Watch trial N, Soak, webcam capture on Vesper, the last v1 code)

Branch `v2/ui` at **d35021c** in `~/tacit-wt/v2-ui`: main merged in twice (1376045 with ui2's slice 2, one
conflict resolved in NewSkill's imports: ui2's `CONSENT_TEXT` kept, the v1 Studio import replaced by
`LiveCapture`; then 73df806 with ui2's slice 3, clean). Web only. Slice 4 is on main (85174d0).

The e2e port fix is also on its own branch for a quick merge: `v2/ui-e2e-port` = f2cbe04 (one commit on
main 3a3090c, the same diff as 9618704 here).

## What is in it

| Commit | What |
|---|---|
| 36edf4d | **Watch trial N** (DECISIONS 38, robot M3's route): click an episode cell, press Enter on a row of cells, or Watch on a failed episode. A lazy modal re-runs that evaluated episode (`POST /api/v2/robot/evals/{id}/watch`, streamed on `/ws/robot/{run}`) next to its evaluated row, and ends with the backend's verdict: "The replay matches the evaluated trial: this is the episode that was counted", or the differences field by field. `runStream` starts v1 runs and watches through one path (the start/stop generation counter covers both). Mock serves the route and verdict. Checked on main's app with a real eval: matched. |
| ed3019e | **Soak** from the deploy step while the server runs: minutes, the backend's preview `tt tacit deploy tr_… --soak 30m`, Start posts `/deploy/soak`; the step follows the soak job (the app makes it the step's job); the result lands in the server's facts; refusals inline. |
| 9618704 | e2e: `TACIT_E2E_PORT` (default 5719), no reuse of a server already on the port unless `TACIT_E2E_REUSE=1` (a foreign tree's server failed nothing and tested the wrong code); the warm-up tolerates a slow cold start. |
| ee8258d | **Webcam capture on Vesper** (`LiveCapture`, design brief 9): video with overlays on the media surface (REC and time, latest event, coach caption), overlay chips, steps as they close, a folded Telemetry accordion (per-model latency and chip, fps, round trip, skipped frames, events), the coach on the right (questions and answers, "Answer by voice", Hands-free switch, typed answer), "Stop and process" (contrast) → the skill's pipeline. Capture logic unchanged. v1 Studio, CoachPanel, LatencyHud and the old Page shell removed; axe on the webcam view light and dark. |
| ac7a863 | Merge of main (ui2's slice 2). |
| f0a1c23 | **The last v1 code**: no page renders a `.tacit-legacy` island now, so the v1 primitives (Button, Badge, Panel, Tabs, Form, Data, Flow, Overlay, index), LegacyPage, SkillPlayer, ProcessingPanel, speech controls and `legacy.css` are gone (brief 3: old tokens only until the last old page is gone). Restyled the four remaining users: footage credit, the twin's and the sim's 3D labels, the sim viewer background. |

## Decisions (mine)

- Watch opens from the grid itself (cell, Enter) and from each failed episode; the verdict is shown only
  as the backend states it.
- The capture keeps v1's logic hooks (`useCapture`, camera, microphone with the echo guard, the coach's
  voice queue); only the presentation is new.
- Telemetry is folded by default (brief 8.2 "Demote"); the per-model rows live inside it.

## How to check it

```
source ~/tacit/.orchestration/v2/env.sh; cd ~/tacit-wt/v2-ui/web
npm run typecheck && npm run lint && npm test && npm run build      # vitest 57/57
grep -rlE 'mockFetch|tacit\.mock|page-primitives' dist | wc -l      # 0
find dist -name '*.mp4' | wc -l                                      # 0
TACIT_E2E_PORT=5718 npx playwright test --project=smoke              # 117
```

At d35021c from a cold Vite: typecheck, lint, build green; vitest 57/57; 0 mock strings, 0 remote fonts, 0
`.mp4` in dist (`evidence/ui/slice5/gates.txt`); Playwright 136/136, 117 smoke + 19 screenshots
(`evidence/ui/slice5/e2e.txt`; the same at f0a1c23 before the second merge, `e2e-f0a1c23.txt`;
screenshots of every route light/dark in `evidence/ui/slice5/*.png`). Real app (main's backend on a copy
of the box's home): a watched episode matched, `evidence/ui/slice5/real/watch-*.png`.

## For qa

- New test ids: `watch-episode`, `watch-status`, `watch-line`, `watch-evaluated`, `watch-verdict`,
  `watch-play`, `watch-stop`, `watch-replay`, `watch-{target|baseline}-{seed}`; `deploy-soak`,
  `soak-minutes`, `soak-command`, `soak-start`, `soak-refusal`; `live-capture` (now the Vesper view),
  `capture-state`, `capture-start`, `capture-stop`, `camera-preview`, `live-stage`, `capture-event`,
  `coach-caption`, `capture-layer-{hands|gaze|objects|pose}`, `capture-steps`, `capture-telemetry`
  (an accordion: the `latency-*` rows appear when it is opened), `coach-panel`, `coach-question`,
  `expert-answer`, `coach-talk`, `coach-hands-free`.
- Mock switch `tacit.mock.simspeed` (frames per tick for sim streams).

## Next (my card)

The card's checklist is done once this merges. Left for whoever takes it: real-stack screenshots of the
capture view with a camera, and the exchange client code ui2 is removing.
