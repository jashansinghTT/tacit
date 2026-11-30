# Handoff: app, GRAMMAR contract test and slice 6 (people, consent, box)

Branch `v2/app` at `da8c2a6`, 3 commits on main `a38a649`:

```
da8c2a6 Report devices, host load and who serves each chip on /api/box
d8dcecf Name the expert and trainee, and carry the expert's consent
b9cd603 Check that the preview grammar matches the real tacit CLI
```

## What it gives
- **Release** (your 18:23 ask): v2.0.0b1 = `fc51e7e46455d2478960f189da12fbbaeae05bfb` on a38a649 (sent; evidence/app/release.md).
- **tests/contract/test_grammar.py**: walks the Typer tree; every `commands.GRAMMAR` verb exists with enough
  positionals and every flag. Robot verbs are strict xfail while tacit.cli.robot is absent; robot's current
  branch already satisfies the table (checked against its worktree), so they pass the moment it lands.
- **People and consent** (CONTRACT 2b): expert and trainee are free-text names (person rows `x_<slug>`); skills keep
  the `expert` object `{id, name, title}` both UIs read (PATCH takes a string). `consent` has the contract keys
  `{motion_data, video, by, at}` with the v1 keys mirrored; new skills have no consent until given (capture form or
  PATCH). `tacit.people.require_consent(skill)` → 409 `consent_required` (the robot card calls it in exports of human
  motion). Lesson sessions take `trainee`. CLI: `skill ingest --expert NAME --consent`, `skill consent <skill> [--by] [--revoke]`.
- **/api/box**: `host_load {cpu_pct, ram_pct, ram_gb (total), cpus}`, `devices` from sysfs/hwmon, and per chip
  `served_by {bundle, container, started_by_tacit}`, `serve_command`, `recipe_group`, `optional`.
- docs/API.md section "People, consent and the box".

## Decisions I made
- **Contract shape:** `expert` stays an object, not a bare string (both UIs read `expert.name`; a string would break them).
  Please amend CONTRACT 2b's wording.
- **No `tt device status` in the app:** devices come from sysfs only. Tried once, `tt device status` hung (20 s) and left
  a tt-smi child in D state holding /dev/tenstorrent/0-2 open, blocked like the stray tt-flash. I SIGKILLed it at
  18:26Z; SIGKILL is pending; it was still in D state at 18:31Z. **Chip 3's owner should know before restarting GR00T**
  (same handling as DECISIONS 23).
- Sample skills seeded from stock clips keep v1's auto-consent (their licence covers use); uploads and live captures
  start without consent.

## Gate evidence
- backend **133 passed**; tests/contract **40 passed, 6 xfailed** (robot verbs); sim **37 passed, 2 skipped**.
- Real box (:18711, read-only): evidence/app/slice6-box-people.md. Four devices at 43-48 °C, 1350 MHz; host 249.3 GB,
  16 CPUs; chips 0-2 `ok` with their containers, chip 3 `down` (optional); a live skill with `expert: "Ana Silva"` has no
  consent until `tacit skill consent` gives it.

## Next (after review)
- Slice 7 (degraded mode fast: skip a model whose health failed recently), `tacit run` once robot's API is on main,
  README/OVERVIEW quick start (slice 9), release after the next merge.
