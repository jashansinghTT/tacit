# Status: cli

State: running
Updated: 2026-12-10 19:10 UTC

## Works

- Base: `origin/main` (4ce8aaf, tt 1.3.1). Why: CONTRIBUTING.md and the feature-branch-pr skill say branch from and target `main`; releases are tags on `main`; `beta/1.3` is behind main.
- Baseline on origin/main: 2080 passed, 11 skipped, 1 failed (`tests/unit/test_launchers.py::test_openwebui_plans_a_pull_and_a_run_and_asks_first`: TT Studio's open-webui holds :3080 here; lead OK'd deselecting it). evidence/cli/baseline-main.txt.
- d5100e4 "Add `tt robotics`, a pass-through to TT-Robotics": one `Verbatim` command under Workloads, nothing parsed, `exec_tty`; lazy uv tool `tt-robotics[robot]` at release commit 53dc37e; env per v3 D16. 16 tests + fake `tt-robotics`; mutation-checked.
- f052c77 (was 3e4f64c) "Carry the Hub's pipeline_tag in `tt model list --json`" (v3 D18): #149's BundleInfo field; six curated robotics bundles tagged in community_catalog.toml (generated JSON rebuilt, `--check` green); tests at build, bundles and CLI level; mutation-checked.
- 0a811a1 (was a2f43e0) "Say what the first `tt robotics` is waiting for" (v3 D23): one line before the install ('Installing TT-Robotics for its first use (once per version, about 2 GB on disk)…'), then tt's existing uv progress row; not printed when installed at the pin or overridden; tested; render in evidence/cli/first-use-render.txt.
- 19:09 UTC: f052c77's new build test moved down the file (folded in by autosquash; content otherwise identical) so the branch and #139 merge cleanly in either order; they conflicted textually in tests/unit/test_community_catalog_build.py. Suites: a2f43e0 and 3e4f64c 2100 passed, 11 skipped, 1 deselected; rebased head 0a811a1 running (suite-0a811a1.txt). Earlier: on b6a6cd8 (= d5100e4 minus a 2-line test lint fix) 2096 passed, 11 skipped, 1 deselected; on the integration build (branch + #139 + local supplement) 2139 passed, 11 skipped, 1 deselected.
- Integration tt: staging built (~/.local/share/tt-robotics-v3/staging/bin/tt, tt 1.3.1) by ~/.local/share/tt-robotics-v3/build-integration.sh; TT-Robotics release commits in my clone (integration-0d0aaaf = 1b2fb81).
- Issue draft for the user: .orchestration/v3/tickets/tt-cli-smi-timeout.md (not filed).

## Next

1. Staging proof 1 PASSED (evidence/cli/staging.txt: tt --version, tt robotics --version/--help, forwarded verbs incl. exit 2, tt serve --help; first install 2971 s, bandwidth-bound; 1.9 GB on disk).
2. Running: staging proof 2 at TT-Robotics release integration-22bdfb6 (main with core slices 1-2, as the lead asked; staging-2.txt), the suite on 0a811a1, the suite on integration cfa6795.
3. Then: build-integration.sh live, tell the lead; human pass (human-pass.sh -> human.md); verification report; handoff; review.

## Blockers

None (the install is slow, not blocked).

## For the lead

- README links TT-Robotics' guide at https://github.com/jashansinghTT/tacit/tree/main/docs/robotics (docs card's path; confirm when docs lands).

## Needs the user

- Push TT-Robotics main + its release tag before the tt-cli branch: the tt-robotics pin is a local release commit until then.
- File the tt-cli issue drafted in tickets/tt-cli-smi-timeout.md if wanted.
