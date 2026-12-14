# qa's final pass on the released build: the runbook (written 23:17 UTC, before the release)

Starts when the lead says the local tag is cut, cli bumped the pin, the team's tt is rebuilt and the app restarted.
Every step from a fresh `bash -l` + `source ~/tacit/.orchestration/v3/env.sh`; the inbox is re-read for windows before
any real-API step; times from `date -u`; output into `evidence/qa/final/`.

## A. No window needed (read-only, one request at a time)

1. `tt robotics --version` = the release commit; `tt robotics --help` panels in stage order.
2. `tests/e2e/v3` through `tt robotics` (QA_URL = qa's app on :8760 restarted on the tag, QA_SIM_POLICY_URL = qa's CPU
   reference server on :8769): expect all pass, 3 opt-in skipped.
3. `web/e2e/v3` on :8760 (light and dark), then a short browser look at the reference app on :8711 (Models, a model's
   Check, Train, Datasets, Skills) and the `web/e2e/v2` read-only specs on :8711.
4. Re-checks through the team's tt: F15 (`spec --recorded DIR` hint → `check --recorded DIR`, exit 0), F16 (`demo
   up` names `tt robotics demo setup`; read from the code path or a fresh-home `demo up` in step B), first-steps
   steps 1 and 3-5 read-only against X-VLA.

## B. One chips 0-2 window from the lead (~20 min; every card told before and after; D29/D31)

1. Stop: `TT_ROBOTICS_HOME=~/.local/share/tt-robotics-v3/demo-home tt robotics demo down`.
2. F9 (vision absent): from a brand-new home, `tt robotics serve --stack reference --dry-run`: expect it to plan
   vision with the manifest found in another home (core 927a549/c0d91c4), not a failure; docker unchanged.
3. stacks.md as written, from that home: `serve --stack policy-perception --dry-run`; `serve --stack reference --port
   1234` (usage error); `serve --stack fault.yaml` (exit 1, one card naming the failed instance, rollback, chips free);
   `--keep-going` (the rest kept); `stop --stack fault.yaml`; `serve --stack reference` cold (exit 0 only when every
   endpoint answers; time); `status --stack reference`; `stop --stack reference` (docker: none of them; X-VLA kept;
   chips 0-2 free) = 674.2, 674.3, 674.5, 676.2, 677.3 on what ships.
4. Restore: `TT_ROBOTICS_HOME=…/demo-home tt robotics demo up`; check `demo status` there and the app on :8711.

## C. Report

`evidence/qa/final/README.md` (versions, counts, rows confirmed, anything open), verdicts to the lead.
