# 675.UI human pass (and 676.UI as far as main goes): the Models page on main's backend

Done means (ACCEPTANCE 675.UI): "The Models page lists the same rows, with the same verified marking, and shows the
command." 676.UI: "Serve from the Models page: confirmation for unverified, the command, a live log, the ready
state." Checked as a person would, in Chromium 1255 (Playwright-driven, headless: this box has no display), against
main's real backend, not the mock. Raw log with times: `675-ui-human.txt`; the script that clicked:
`675-ui-human.mjs` (it presses Serve only on a model whose container runs, checked with `docker ps` right before).

## What ran

- Backend: main's code from main's venv, as the lead said (19:02 inbox): `TT_ROBOTICS_HOME=/tmp/ui-main-home.RFV4
  TT_ROBOTICS_WEB_DIST=~/tacit-wt/v3-ui/web/dist ~/tacit/.venv/bin/python -m tt_robotics.cli demo serve --port 8740`,
  started 19:06:40 UTC; `~/tacit` at `aae7085` (core slices 1 and 2). `GET /api/health` → `{"ok":true,
  "version":"2.0.0b2","home":"/tmp/ui-main-home.RFV4",...}`.
- Web: `v3/ui` at `90f2028` (main merged in at `72fa5c4`), `npm run build`; `grep -rl mockFetch dist` empty.
- What main's API has: `GET /models` (200, 11 rows, 2.5 s cold), `POST /serve` (core's slice 2); `/status`,
  `/stacks`, `/logs`, `/stop`, `/spec`… answer the catch-all 404 (GET) or 405 (POST).

## What I did and saw (19:14:08-19:14:16 UTC)

| # | Did | Saw |
|---|---|---|
| 1 | Opened `http://127.0.0.1:8740/` | "Models"; the catalog: 11 rows, the same ids, names and order as `GET /api/robotics/models`: GR00T N1.5, N1.6, N1.7, RLDX 1 PT IMG, RLDX 1 PT, xvla base (policy), HaMeR, Gaze-LLE, RF-DETR, VGGT-1B (perception) with the green "Verified" shield; `jashansinghTT/cohost-speech-blackhole` "Whisper large-v3 (Speech co-host)" with the amber "Unverified" tag. The same `verified` as the API row by row (automated: `e2e/models.spec.ts` against :8740, 1 passed at 19:11). |
| 2 | Read under the table | `$ tt model list --include-unverified --json --hw p300x2` "tt's catalog for p300x2, read 14 s ago. This tt has no pipeline tags, so robotics models are found by their ids." Copy button → clipboard holds that command. |
| 3 | Running, Stacks | One line each, no failure card (v3 D21): "Not in this build of the app yet. `tt robotics status` shows what runs, from a terminal on the box." / "… `tt robotics serve --stack FILE` serves one …". |
| 4 | Policies / Perception / All | 6 / 5 / 11 rows. |
| 5 | On disk only; Other boards too | 9 rows (the two RLDX not on disk); tt's command unchanged (TT-Robotics filters). With "Other boards": `... --json --all`, 11 rows. While a filter's list loads, the rows on screen stay, dimmed (fixed in `90f2028`, see below). |
| 6 | Serve on GR00T N1.6 (verified) | The dialog: bundle, policy, HuggingFace + Verified, p150, "On disk", `$ tt robotics serve changh95/GR00T-N1.6-3B-p150`, no confirmation. Not pressed: on main this starts GR00T on a chip I do not own (`675-ui-real-serve-light.png`). |
| 7 | Serve on the unverified speech co-host | The warning and "Serve this unverified bundle"; Serve disabled until ticked. Ticked, Serve: core refused before starting anything: "jashansinghTT/cohost-speech-blackhole is already serving (tt-model-cohost-speech-blackhole-p150, chip 1)." and the next step `$ tt model stop jashansinghTT/cohost-speech-blackhole`. No job started (`676-ui-real-refusal-light.png`). |
| 8 | Serve on X-VLA | Skipped by the guard: its container was not running at 19:14 (policy's chip 3 schedule), so Serve would have started it. |
| 9 | Keyboard only | Tab reached the first Serve button, Enter opened the dialog (focus on its Close button), Escape closed it and focus returned to the Serve button. |
| 10 | Dark theme | Same page in dark (`675-ui-real-dark.png`). axe WCAG 2.2 AA against :8740 at 19:11: `/` and `/skills`, light and dark, 4 passed. |
| 11 | `/models/gr00t`, `/skills` | "Not in this build of the app yet. `tt robotics status` shows gr00t and what else runs …"; Skills at `/skills`. |

Console errors: only the 404s of `/status` and `/stacks` (once per page load: the page stops asking) and the 409 of
the refused serve.

Found and fixed during the passes (each a commit with its reason): the mock put `--cached` into tt's command, the real
API does not (`8784623`); a filter change emptied the table into a skeleton for the seconds tt takes (`90f2028`).

## Done means, point by point

| Point | Verdict |
|---|---|
| 675.UI: same rows as the API / `tt robotics list` | PASS (11 of 11, same ids and order; automated against :8740 too) |
| 675.UI: same verified marking | PASS (10 Verified, 1 Unverified, as the API; obvious at a glance) |
| 675.UI: shows the command | PASS (the catalog's tt command, copyable; each Serve dialog shows `tt robotics serve ID`) |
| 676.UI: confirmation for unverified | PASS on main's API (the tick box; core's 409 confirm_required is its server-side twin) |
| 676.UI: the command | PASS (the dialog's command; a refusal's next step) |
| 676.UI: a live log, the ready state | NOT RUN on hardware: a real serve needs a chip this card does not own; on the mock: PASS (`e2e/models.spec.ts`, job command, checklist, live log, "Ready. It answers at …"). Asked the lead for a window or for the owner to press Serve once. |
