# DEVSTACK-678: co-host support (dependency)

Status on 2026-12-10 23:55 UTC: Done except the user's parts: the org move (678.2), publishing the vision co-host
(678.4) and a tt-cli release with #139 (678.5).

## What was done

A co-host package runs several small models in one container on one chip; the reference app uses one for vision and
one for speech. The tt-model side merged upstream (tt-model-manager #214 and #215, 2026-11-30), tt-cli `main` pins a
tt-model that can serve a co-host package (d121c50), and the vision co-host was built with `tt-model package` and
checked against the standalone models (pcc 1.0). This was done in v2's upstream card; v3 relies on it for the
reference stack. The runtime still lives in a personal repository, the vision package is not published, and the
released tt-cli does not yet include #139.

## Definition of done

| # | Point | Result | Evidence |
|---|---|---|---|
| 678.1 | tt-model-manager #214 and #215 merged | PASS (GitHub) | — |
| 678.2 | The co-host runtime lives in the tenstorrent org | NOT RUN: Needs you (org move) | — |
| 678.3 | tt-cli's pinned tt-model can serve a co-host package | PASS (v2 evidence/upstream/5-hardware-check.md); re-checked by core | — |
| 678.4 | Vision co-host built by `tt-model package`, published, outputs match standalone | built: PASS; published: NOT RUN: Needs you | — |
| 678.5 | `tt serve` of the published speech co-host package on a clean QuietBox 2 with released tt-cli | NOT RUN: Needs you (#139 released and the speech package published, 678.4); nothing left for the team: the integration build serves the speech co-host in the reference stack (674.2) | — |

## Where

TT-Robotics `main`, local, not pushed:

- `1a39faa` Merge v2/upstream: Tacit on tt-model main and tt-cohost (v2; `models/cohost-vision/`).
- In v3 the co-hosts are served through `stacks/reference.yaml` (`1af337a`, core slice 4); `ea23c0b` (core slice 6)
  made the vision co-host's README and `tt-model.yaml` paths come from the checkout.

The release tag `v2.1.0b1` (`1e4a07f`: main 2e3d9d5 plus the built web UI) contains them; local, not pushed.

Upstream: tt-model-manager #214, #215 (merged); tt-cli #139 (co-host support, open, not merged); runtime at
`jashansinghTT/tt-cohost`.

## Left, and whose

- Nothing for the team.
- Needs the user: move `jashansinghTT/tt-cohost` into the tenstorrent org (678.2).
- Needs the user: publish the vision co-host package (678.4).
- Needs the user: merge and release tt-cli #139, then serve the published speech co-host on a clean QuietBox 2 with
  the released tt-cli (678.5).
- To pass on (from STATUS.md, not a row of this ticket): the vision co-host hung under a burst of concurrent requests
  on this box; core restarted it through tt (`.orchestration/v3/evidence/core/vision-cohost-hang.md`).
