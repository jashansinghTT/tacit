# v3 acceptance suite (CLI and /api/robotics)

Executable checks of `.orchestration/v3/ACCEPTANCE.md` against the real box: `tt robotics …` as a person types it and
the app's `/api/robotics` routes. Tests are tagged with the row they check (`@pytest.mark.row("677.1")`). The browser
half is `web/e2e/v3/`.

```bash
.venv/bin/python -m pytest tests/e2e/v3                     # read-only: nothing starts, stops or loads a model
QA_LOAD=1 .venv/bin/python -m pytest tests/e2e/v3           # also a held TTS request (677.4) and a CPU train + sim (680.2)
QA_HARDWARE_OWNER=1 .venv/bin/python -m pytest tests/e2e/v3 # also what starts or stops models (only the chip owner)
QA_STRICT=1 .venv/bin/python -m pytest tests/e2e/v3         # a verb or route that has not landed fails instead of skipping
```

Main's code without the forwarder (the integration tt installs TT-Robotics from a release commit, which can lag main):

```bash
QA_CLI="$PWD/.venv/bin/tt-robotics" TT_ROBOTICS_FRONTEND=tt QA_URL=http://127.0.0.1:8760 .venv/bin/python -m pytest tests/e2e/v3
```

The browser half (Playwright, light and dark, axe on every page it opens, no console errors), from `web/`:

```bash
QA_URL=http://127.0.0.1:8760 npx playwright test -c e2e/v3/qa.config.ts
```

| Variable | Default | Meaning |
|---|---|---|
| `QA_CLI` | `tt robotics` | the command under test |
| `QA_TT` | `tt` | tt itself (675.4 compares with `tt model list`) |
| `QA_URL` | `http://127.0.0.1:8710` | the app whose `/api/robotics` is read (qa's own app runs on 8760) |
| `QA_SIM_POLICY_URL` | unset | a CPU reference policy server for `sim MODEL` (`python -m tt_robotics_sim.serve --policy best.pt --port P`); its tests skip without it |
| `QA_EVIDENCE` | `~/.local/state/tt-robotics-qa` | each run writes `runs/<UTC>-v3/` (one `.txt` per test with what it ran and saw, `results.json`, `results.md`); the browser half `pw/<UTC>-v3/` |

Safety: serve checks use an unverified bundle whose weights are not on the box, with `--offline`, so they are refused
before anything starts even if the confirmation regressed. The policy checks send one request at a time to the policy
that serves (`bench -n 5`). `stop`, `demo up` and stack bring-ups are `owner` tests. `test_676_serve.py` still runs
`serve` (a dry run and refusals): during another card's chip window leave it out with `-k "not 676"` (v3 D31 c: only
the window's card runs serve, stop or deploy, dry runs included).

| File | Rows |
|---|---|
| `test_cli.py` | 675.1 (panels in stage order, every verb's help), exit 2 on a usage error, `--version`, the old names' one-line note (v3 D3) |
| `test_675_list.py` | 675.2-675.4, 675.UI (the API lists the same rows) |
| `test_676_serve.py` | 676.3, 676.4, 676.UI (409 `confirm_required`, 400, 404) |
| `test_677_status.py` | 677.1, 677.2, 677.4 (`QA_LOAD`), 677.UI (status and logs routes) |
| `test_674_679_stacks_demo.py` | 674.2 (unknown stack), 674.4, 679.3, 679.5 |
| `test_681_684_policy.py` | 682.2, 682.UI, 683.1-683.3, 683.UI, 684.1 |
| `test_680_685_train_sim.py` | 680.2 (`QA_LOAD`), 680.3 (`/chips`), 680.6, 680.UI |
| `test_685_sim.py` | 685.1 (full episodes with a task check), 685.3 (a smoke test claims no success; a policy the scene cannot drive is refused, exit 7) against a CPU reference policy server named by `QA_SIM_POLICY_URL` |
| `test_686_dataset_finetune.py` | 686.1 (LeRobot and ROS 2 against recorded specs, convert then validate, the served policy), 686.2 (finetune exit 7), 686.UI (API) |
| `web/e2e/v3/pages.qa.ts` | 680.UI (Train: chips as /chips, tasks, a run and its checkpoint; playback with `QA_LOAD=1`), 686.UI (Datasets: field errors against a spec on disk, a dataset that fits; finetune why-not), 684.UI (Bench, 5 requests) |
| `web/e2e/v3/robotics.qa.ts` | 675.UI, 676.UI (Serve asks, not started), 677.UI (Logs, Stop named, not started), 682.UI, 683.UI (run, curl, field errors), 685.UI (the Sim tab's command exists), Runs |
