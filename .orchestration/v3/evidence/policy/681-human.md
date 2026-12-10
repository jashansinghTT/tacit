# DEVSTACK-681 policy-server contract: human pass

Fresh `bash -l`, `source ~/tacit/.orchestration/v3/env.sh`, `tt-robotics` from v3/policy's build on PATH
(`~/tacit-wt/v3-policy/.venv/bin`; `tt robotics …` forwards to it verbatim, v3 D16), run from `/tmp`.
Raw output with `date -u` times: `human-pass-raw.txt`.

| # | Done means | What I did | Result |
|---|---|---|---|
| 681.1 | Contract written, agreed with the bundle author, published in tt-model-manager docs | Written: `docs/POLICY-SERVER.md`, `schemas/policy-server/*.schema.json` (generated from `robotics/policy/contract.py`; `test_the_json_schemas_are_generated_from_the_contract` fails on drift). | written: PASS; agreement and publication: NOT RUN, Needs you (Hyunggi Chang; a tt-model-manager docs PR) |
| 681.2 | X-VLA serves a structured `/info` and a `/demo` that passes against its own server | Patch `xvla-contract.patch` (120 lines, `code/tt/server/app.py`). Device-free: the patched server with a fake policy passes `check` as contract "full" (`xvla-patch-check.txt`). Against the real server on chip 3: see `bundles-on-qb2.md` (X-VLA). | patch + device-free: PASS; publishing: NOT RUN, Needs you |
| 681.3 | All four bundles pass a device-free contract check against recorded responses | 18:44:42-18:44:43Z `tt-robotics check --recorded tests/fixtures/policy/<bundle>` for N1.5, N1.6, N1.7, xvla-base: all exit 0 (X-VLA "contract: reduced" through the adapter). Fixtures are derived from each bundle's code at pinned revisions (`source.json`), since none of the four serves on this box yet. | PASS (derived fixtures; replaced by recordings when a bundle serves) |
| 681.4 | No per-model code to read a bundle's inputs, outputs or timing | `test_the_library_has_no_per_model_code` walks the library's AST (names, attributes, string literals other than docs) for GR00T/DROID/X-VLA tokens; only `adapter.py` (the documented X-VLA exception) is exempt. | PASS |
