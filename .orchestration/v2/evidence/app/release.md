# deploy/release.sh: local release v2.0.0b1

2026-11-30T17:37:31Z. Run from the v2/app worktree: `deploy/release.sh --ref main` (env.sh: Node v24.22.3, uv).

```
 ✓ base main 3d4f3ed, version 2.0.0b1, tag v2.0.0b1
 ✓ web UI built with Node v24.22.3 (9.3M)
 ✓ release commit f2e4930905801db07495ba3147e97bdffacb18f2
 ✓ wheel tacit-2.0.0b1-py3-none-any.whl builds from it with the UI inside
 ✓ tag v2.0.0b1 -> f2e4930 (local; never pushed)
f2e4930905801db07495ba3147e97bdffacb18f2
```

Release commit `f2e4930905801db07495ba3147e97bdffacb18f2` = main `3d4f3ed` + web/dist (force-added). Local annotated tag `v2.0.0b1`. Nothing pushed.

## The path tt uses: uv tool install from git at the sha (scratch UV_TOOL_DIR)
```
$ uv tool install --python 3.12 "tacit @ git+file:///home/jashan/tacit@f2e4930905801db07495ba3147e97bdffacb18f2"
 + websockets==17.4
Installed 1 executable: tacit
$ tacit --version
tacit 2.0.0b1 (f2e4930)
$ TACIT_HOME=<scratch> TACIT_PORT=18712 tacit serve; curl /api/health; curl /
{"ok":true,"version":"2.0.0b1","home":"…/git-install/home","recipe":"default","pid":…}
/ 200 text/html; <title>Tacit · Teach a robot by showing it</title>
```

`tacit --version` reads the commit from PEP 610 direct_url.json (vcs_info), so a git install names its release sha.

Dry run first: `deploy/release.sh --no-tag --ref main` built and checked a release commit (045abfc) in 33 s and left no worktree behind.

## Redo from current main (2026-11-30T17:40:16Z)

The lead rewrote two unpushed state commits on main (3d4f3ed → c3be14b) to drop Playwright traces; the release had to sit on main's new history.
```
$ deploy/release.sh --ref main --force
 ✓ base main 46a941a, version 2.0.0b1, tag v2.0.0b1
 ✓ web UI built with Node v24.22.3 (9.3M)
 ✓ release commit cbc18b41d9f03a879f71390f0f8fc64641d41aca
 ✓ wheel tacit-2.0.0b1-py3-none-any.whl builds from it with the UI inside
 ✓ tag v2.0.0b1 -> cbc18b4 (local; never pushed)
cbc18b41d9f03a879f71390f0f8fc64641d41aca
$ git merge-base --is-ancestor main v2.0.0b1  # yes: the release parent is main 46a941a
$ uv tool install "tacit @ git+file:///home/jashan/tacit@cbc18b41d9f03a879f71390f0f8fc64641d41aca"; tacit --version
tacit 2.0.0b1 (cbc18b4)
$ git tag --contains f2e4930   # (nothing: the old release commit is unreferenced)
```

**Current release: v2.0.0b1 = `cbc18b41d9f03a879f71390f0f8fc64641d41aca`** (supersedes f2e4930).

## Re-release after slice 3 merged (2026-11-30T17:56:50Z)
```
$ deploy/release.sh --ref main --force
 ✓ base main 8c61b69, version 2.0.0b1, tag v2.0.0b1
 ✓ web UI built with Node v24.22.3 (9.3M)
 ✓ release commit 04c9a9713eae420a066c620bca87a4f7414b6dd6
 ✓ wheel tacit-2.0.0b1-py3-none-any.whl builds from it with the UI inside
 ✓ tag v2.0.0b1 -> 04c9a97 (local; never pushed)
04c9a9713eae420a066c620bca87a4f7414b6dd6
$ uv tool install "tacit @ git+file:///home/jashan/tacit@04c9a9713eae420a066c620bca87a4f7414b6dd6"; tacit --version; tacit recipes --json
tacit 2.0.0b1 (04c9a97)
default …/site-packages/tacit/_recipes/default.toml
(commands: serve recipes status up down vision)
```

**Current release: v2.0.0b1 = `04c9a9713eae420a066c620bca87a4f7414b6dd6`** (main 8c61b69 + web/dist; contains tacit up/down/status/recipes and vision build). Supersedes cbc18b4.

## Release after the optional-groups merge (2026-11-30T18:23:47Z)
```
$ deploy/release.sh --ref a38a649 --force
 ✓ base a38a649 a38a649, version 2.0.0b1, tag v2.0.0b1
 ✓ web UI built with Node v24.22.3 (9.4M)
 ✓ release commit fc51e7e46455d2478960f189da12fbbaeae05bfb
 ✓ wheel tacit-2.0.0b1-py3-none-any.whl builds from it with the UI inside
 ✓ tag v2.0.0b1 -> fc51e7e (local; never pushed)
fc51e7e46455d2478960f189da12fbbaeae05bfb
$ uv tool install "tacit @ git+file:///home/jashan/tacit@fc51e7e46455d2478960f189da12fbbaeae05bfb"; tacit --version
tacit 2.0.0b1 (fc51e7e)
recipes: vision, speech, llm required; gr00t optional
commands: serve setup recipes status up down open vision jobs logs cancel skill audit lesson
```

**Current release: v2.0.0b1 = `fc51e7e46455d2478960f189da12fbbaeae05bfb`** (main a38a649 + web/dist; ui slice 1, setup, the app verbs, optional groups, pipeline preview). Supersedes 04c9a97.

## Release with tacit run (2026-11-30T18:58:41Z)
```
$ deploy/release.sh --ref 37c3ff6 --force
 ✓ base 37c3ff6 37c3ff6, version 2.0.0b1, tag v2.0.0b1
 ✓ web UI built with Node v24.22.3 (9.4M)
 ✓ release commit bde41724264e4cb08714a13b7c14a7419c35d730
 ✓ wheel tacit-2.0.0b1-py3-none-any.whl builds from it with the UI inside
 ✓ tag v2.0.0b1 -> bde4172 (local; never pushed)
bde41724264e4cb08714a13b7c14a7419c35d730
$ uv tool install "tacit @ git+file:///home/jashan/tacit@bde41724264e4cb08714a13b7c14a7419c35d730"; tacit --version
tacit 2.0.0b1 (bde4172)
commands: serve setup recipes status up down open vision run skill audit lesson jobs logs cancel train eval export deploy task dataset sim
```

**Current release: v2.0.0b1 = `bde41724264e4cb08714a13b7c14a7419c35d730`** (main 37c3ff6 + web/dist: tacit run, the robot verbs, degraded mode). Supersedes fc51e7e.

## Re-release on c9f4985 (2026-11-30 ~20:25Z)
`deploy/release.sh --ref c9f4985 --force` (Node v24.22.3): base c9f4985 (main: content fixes, the run job, the ingest
preview, the QA-title fix, the /api/box null fix, cli's three findings), web UI 9.4M, release commit
`96e61246f88c8ebe9dd3d4c5bb2d2843f3c96504`, wheel builds with the UI inside, local tag v2.0.0b1 -> 96e6124 (moved; never
pushed). Check, the path tt uses (scratch UV_TOOL_DIR): `uv tool install --python 3.12 "tacit @ git+file:///home/jashan/tacit@96e6124…"`
3 s (warm cache); `tacit --version` → `tacit 2.0.0b1 (96e6124)`; `tacit serve` on :18712 → /api/health ok, `/` 200 text/html;
`POST /api/skills/sk_nope0000/run` → 404 not_found (the route is there); preview key ingest with source live → command null
+ note; `tacit run --help` has --from and --detach. Check app stopped, scratch dir deleted.

## Re-release on 47d84b4 (2026-11-30 ~21:42Z)
`deploy/release.sh --ref 47d84b4 --force` (Node v24.22.3): base main 47d84b4 (robot's export fix, the title fix, DECISIONS
35, the consent card, ui slice 3, ui2's Lessons and player), web UI 9.4M, release commit
`8174a3465cc331b8c42a170502685dc2a4873f5d`, wheel builds with the UI inside, local tag v2.0.0b1 -> 8174a34 (moved; never pushed).
Check as tt installs it (scratch UV_TOOL_DIR): `uv tool install --python 3.12 "tacit @ git+file:///home/jashan/tacit@8174a34…"`
2 s (warm cache); `tacit --version` → `tacit 2.0.0b1 (8174a34)`; `tacit serve` on :18712 (scratch home):
/api/health ok; `/` and `/lessons` and `/lessons/<id>` 200 text/html; /assets/index-*.js 200 (241 KB), index-*.css 200,
/assets/Lessons-*.js 200 (7.8 KB) and Lesson-*.js 200 (84 KB, the player); /api/learn/lessons 200 `[]` (empty home),
/api/learn/progress 200. Check app stopped, scratch dir deleted.

## Re-release on 1376045 (2026-11-30 22:57Z)
`deploy/release.sh --ref 1376045 --force` (Node v24.22.3): base main 1376045 (adds ui2's slice 2: Skill -> Lesson and
Audit, Settings; and everything since 47d84b4: audit preview, /api/health data, /api/box ps_command, interrupted-job
log line, pyzmq in the robot extra), web UI 7.7M, release commit `3bdf2bc5dd8816b09dbe5842cdb48832c4099bc3`, wheel builds
with the UI inside, local tag v2.0.0b1 -> 3bdf2bc (moved; never pushed).
Check as tt installs it (scratch UV_TOOL_DIR): `uv tool install --python 3.12 "tacit @ git+file:///home/jashan/tacit@3bdf2bc…"`;
`tacit --version` → `tacit 2.0.0b1 (3bdf2bc)`; `tacit serve` on :18712 (scratch home), one live skill created:
/api/health ok (with `data`); `/`, `/lessons`, `/lessons/<id>`, `/skills/<id>`, `/skills/<id>?tab=audit`,
`/skills/<id>?tab=lesson` 200 text/html; all 61 assets 200 (Skill-*.js 202 KB holds the Audit and Lesson tabs,
Lesson-*.js 61 KB, Lessons-*.js 8 KB); /api/skills/<id>, /audits, /pipeline, /api/learn/lessons and /lessons/<id> 200.
Check app stopped, scratch dir deleted.
