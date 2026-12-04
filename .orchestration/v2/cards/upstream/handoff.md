# Handoff: upstream

The stack is on tt-model-manager `main` with the tt-cohost runtime. Evidence: `evidence/upstream/1-…5-*.md`.

| Step | Result |
|---|---|
| 1 tt-cohost | PR #1 merged (green CI; 49 tests + ruff locally) → main 394f45d |
| 2 speech r4 | Built with tt-model main d121c50: base `tt-model/fish-s2-pro:d8a9609c43af` + tt-cohost 394f45d + r3's member code (from r3's layers). Chip 1: ready 96 s, S2 Pro and Music 3 byte-identical to r3 (alone and interleaved), Whisper text identical. Published: Hub main c9c8ebc (r3 at d4c8124). `.repo` label fixed |
| 3 vision + b2 | `models/cohost-vision` built by `tt-model package` (Dockerfile/render_manifest removed); Tacit's tt-model check now requires the tt-cohost cohost kind. Chip 0: every member identical to the old runtime (pcc 1.0, max abs 0; 10/10 under all-four load). Merged to main (1a39faa), release **v2.0.0b2 = 19d170e**, main + tag pushed, install from GitHub checked |
| 4 tt-cli pins | #139 → tt-model d121c50 (7a52d73); #140 (ec76a9a), #141 (2529deb) → Tacit 19d170e; integration re-merged; suites = the PRs' recorded counts + the 2 known /tmp/.env failures; pushed ff; PR bodies' How to test updated (no 4986b0f); TESTING.md B2 (+ B5a) on main 83d81e4 |
| 5 hardware | Cold `tt launch tacit` with no override: vision 36 s, speech 2 m 08 s, llm 3 m 28 s, app; 213 s, exit 0. Both cohost groups run `tt_cohost.launch`. Re-run "already running" 0.5 s, no restarts; `tt model ps` healthy; skill ingested 75 s; `tt launch stop tacit` clean |

Found and fixed on the way: #141 passed tt's tt-model to Tacit only when already installed, so Tacit fell back to the
PATH tt-model (fix 2c94a13, 2 tests, pushed; integration 8224368). Found and documented: a box with speech r3
installed must `tt model pull … --bundle` once (TESTING.md B5a).

Decisions: r3's tensor-cache rewrite moved into `models/cohost_speech/__init__.py` (main's entrypoint is generic); HF
offline env into the profile env (both groups); tt-cli fakes keep the b1 version string (only difference); env.sh drops
and unsets the 4986b0f / local-supplement overrides (old copy in `evidence/upstream/hw/env.sh.before`).

Open (STATUS.md "Needs you" 0-3): **chip 2 is wedged** after the llm's restart (reset stuck in D state since 17:46Z; the
power cycle is the user's call); r3 re-pull for old installs; merge #139 before #140/#141; publishing vision.
Left running: vision chip 0, speech r4 chip 1, GR00T booting chip 3; llm and app down until chip 2 is back.
Scratch to remove if wanted: `~/.cache/tacit-upstream/` (speech sources/build incl. 864 MB OCI export, scratch homes),
image tags `tt-model/cohost-vision:{673994909b88,b1b31424e4b0,build-394f45d96}` (superseded by 47e832b6b3ef).
