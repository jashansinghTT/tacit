# Open-source readiness

State on 2026-12-04, for the review that moves this project into the Tenstorrent GitHub organisation. It records what is
in place, what the scan of the whole history found, and what has to happen to the history before the move. Nothing here
rewrites history: that is a decision for the owner and the open-source programme office.

## In place

| | |
|---|---|
| Licence | `LICENSE` (Apache-2.0, byte-identical to apache.org's text and to the other Tenstorrent repositories), `LICENSE_understanding.txt` (the organisation's hardware and patent statement), `pyproject.toml` `license = "Apache-2.0"` |
| Source headers | `SPDX-License-Identifier: Apache-2.0` and `SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.` on every first-party `.py`, `.sh`, `.ts`, `.tsx`, `.js`, `.mjs` and `.css` file, as `tt-cli`'s CONTRIBUTING asks. `backend/tests/test_spdx_headers.py` keeps it that way. The copyright line is copied from `tt-cli`; the entity and the years are for legal to confirm. Not headed: `.orchestration/` and `deploy/team/` (records), `sim/third_party/` (vendored, own licence), JSON, TOML, YAML and Markdown |
| Notices | `NOTICE` (bundled and fetched third-party material), `web/THIRD_PARTY_NOTICES.md` (every package the web build ships, generated, linked from Settings > About), `sim/third_party/mujoco_menagerie/VENDORED.md` |
| Community files | `CONTRIBUTING.md`, `SECURITY.md` (private reporting; security@tenstorrent.com), `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1; ospo@tenstorrent.com), the README sections that point to them |

## Scan of the whole history

Run 2026-12-04 on a mirror clone of `origin` (every ref: `main`, the three tags, the branches pushed during the
consolidation and the pull-request refs): 716 commits, about 285 MiB of pack.

**Secrets.** [gitleaks](https://github.com/gitleaks/gitleaks) 8.30.1 (release checksum verified), all refs, 58 MB of text
scanned: 2 findings, both false positives (a run id in a results table, and the words "Open WebUI's
keys" in a code comment). A second pass over every added line of every commit, written for this review: no Hugging Face,
GitHub, GitLab, AWS or Slack tokens; no private keys, JWTs, bearer tokens, credentials in URLs, or `password` /
`api_key` assignments; no links into Slack, Jira, Confluence, Google Docs or Glean. One `sk-` match was part of a
Playwright results directory name.

**Not secrets, but not for a public repository either:**

| Finding | Where | Decision needed |
|---|---|---|
| The name of a lab box (one host name) | 5 files at `main` (v1 QA `box.json`), 7 added lines across history. The name of the other box was scrubbed before the first push (DECISIONS 42) | Scrub like the other one (plan, step 2) |
| `/home/jashan/...` paths and the OS user name | about 2,600 added lines in 453 files at `main`, mostly evidence and docs | Replace with `/home/<user>` or accept |
| Example private addresses `10.0.0.5`, `10.0.0.9` | two test files | None: documentation addresses |
| Email addresses of 7 npm package authors | `web/dist/notices.txt`, in the two v2 release commits (`v2.0.0b1` = `7b40637`, `v2.0.0b2` = `19d170e`: `main` plus the built UI, reachable only through their tags) | They are in the packages' own licence text; accept, or release without `notices.txt` |
| Commit identity `jashansingh@tenstorrent.com` | every commit; the author name is spelled three ways | None if the owner agrees; a `.mailmap` would unify the names |
| A colleague's user name | removed from history in DECISIONS 42; the scan above cannot look for a name it is not given | Run `git log --all -p \| grep -i <name>` before publishing |

**Weight.** `main` holds 264 MB of tree, 195 MB of it under `.orchestration/` (2,025 files; 825 screenshots and videos
across the repository, 212 MB). The largest single blob is the 17 MB v1 showreel in `docs/media/`. `.orchestration/` is about 268 of the 366 MB of
unique file contents in the whole history. The pack is 285 MiB, after the first rewrite had cut it from 514 to 270.

## What else the review will ask

- **Where it is today.** The repository is already public, in a personal namespace (`jashansinghTT/tacit`, to be renamed),
  and until this change had no licence file, so by default nobody may reuse it. The consolidation also pushed backup
  branches there (`archive/v1/*`, `devex-02/*`, `integration/*`, `rename/*`), which must not travel with the project.
- **Authorship.** The project was written by a team of AI coding sessions working from cards and decisions kept in
  `.orchestration/` (see `docs/OVERVIEW.md`, "How it was built"). If the organisation has a policy on AI-assisted code
  it applies here; the records show which session wrote what.
- **Third-party content.** Stock footage (Pexels, Pixabay) appears in the v1 showreel and is credited in the app, not
  redistributed as samples. Model licences are mixed (two non-commercial, one research licence, one credit line):
  `NOTICE` and `docs/OVERVIEW.md` say so, and none of the weights is in the repository. The Vesper icons include
  Tenstorrent logos: trademark use is for the programme office.
- **Trademark and name.** `TT-Robotics` is the working name; the organisation's naming review is separate from this one.

## History clean-up plan

Earlier commits planned a clean-up ("Plan the history cleanup") and paused QA for it. It was carried out: the 77 MB
evidence path was removed on 2026-11-30 (DECISIONS 24, commit map in
`.orchestration/v2/evidence/lead/history-commit-map.txt`) and the first host name scrubbed on 2026-12-01 (DECISIONS 42,
`history-commit-map-2.txt`). What remains is below. **Nothing in it has been run.**

Decide first, with the owner and the programme office:

- **Shape.** Recommended: a new repository in the organisation that receives a cleaned copy of `main` and the three
  tags, and nothing else. A transfer of the personal repository would carry every ref and pull request with it, and its
  redirect makes the old URLs keep working but also keeps the old history reachable.
- **`.orchestration/`.** Recommended: publish its Markdown (cards, decisions, plans) and drop its screenshots and videos
  from history (most of the 268 MB above), or leave `.orchestration/` out of the public repository and attach it to a
  release. The README, `CLAUDE.md` and `docs/OVERVIEW.md` point into it, so either choice needs those links edited.

Then, on a fresh clone, with a bundle of the original kept outside the repository (`git bundle create ../tt-robotics-before.bundle --all`):

1. **Rename the repository** and update the links that carry its old name (README, `docs/`, the `[tools.tacit]` entry in
   tt-cli) in the same step.
2. **Scrub text** with `git filter-repo --replace-text replacements.txt`, listing the lab host name (to `<box>`) and,
   if wanted, `/home/jashan` (to `/home/<user>`). Add the colleague's name from DECISIONS 42 to the list and check it is
   gone. Use `--mailmap` if the author names should be unified.
3. **Drop paths** with `git filter-repo --invert-paths --path-glob '.orchestration/**/*.png' --path-glob
   '.orchestration/**/*.jpg' --path-glob '.orchestration/**/*.mp4' --path-glob '.orchestration/**/*.webm'` (the globs the
   owner confirms), and `--path web/dist/notices.txt` for the release commits if the maintainer emails are unwanted.
4. **Keep the tags** the project releases from. Every commit hash changes, including `v1.0.0` and the two release
   commits that tt-cli pins (`19d170e`): cut a new release from the cleaned `main` and re-pin tt-cli to it. Write the
   old-to-new map next to the other two and record it as DECISIONS 44.
5. **Verify.** Compare the tip tree of `main` before and after (only the scrubbed lines and the dropped paths differ),
   re-run gitleaks and the history scan above on the result, run the backend, contract, sim and web suites from a
   clone of it, and check `git count-objects -vH` (target: well under 100 MiB).
6. **Publish** only `main` and the tags (`git push origin main --tags`); do not mirror. Re-upload the v1 release asset
   (`tacit-showreel-1080p.mp4`) to the new repository's release and fix the README link.
7. **Retire the personal repository** (make it private or archive it) once the organisation's repository is live.

## Checklist before the move

- [ ] Legal confirms the copyright entity and years in `NOTICE` and the headers
- [ ] Programme office reviews: AI-assisted code, stock footage in the showreel, model licence wording, trademarks, the name
- [ ] Shape and `.orchestration/` decisions made; clean-up steps above run and verified
- [ ] Rename merged (it is the prerequisite) and tt-cli re-pinned to it
- [ ] Repository settings in the organisation: private vulnerability reporting on, branch protection, CODEOWNERS
