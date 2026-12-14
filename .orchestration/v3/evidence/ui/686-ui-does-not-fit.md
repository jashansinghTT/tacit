# A dataset that does not fit says so (lead 21:45 (1)), on the real API

When: 2026-12-10, 21:57:41-22:00:31 UTC. Where: main's backend at `2edb86c` (core's `23e769f`: a failed command job keeps
its stdout JSON as `job.result`) on :8740, main's venv, scratch home `/tmp/ui-main-home.Pf2S`, my build of `v3/ui`
(`8d949ec`). `686-ui-real-does-not-fit.mjs`, light and dark. No chip touched for the datasets: they were checked against
GR00T N1.7's recording on disk (`/tmp/ui-686/specs/`, a copy of main's `tests/fixtures/policy/`); the Check part read
X-VLA's `/info` only (the observation was refused before `/predict`). No hold window open (inbox read at 21:57).

## What a person sees

| Dataset (vs GR00T N1.7's recording) | Before | Now |
|---|---|---|
| `ros2-mismatch.mcap` | "FAILED", a failure card "9 fields of the dataset do not fit GR00T-N1.7-3B-p150 … The job did not finish." and its detail lines | status "DOES NOT FIT GR00T-N1.7-3B-P150", no failure card; the report: the bag (ROS 2 bag (MCAP): 1 episode, 16 frames, 15 fps; its camera, state and action streams), what GR00T takes, each field with the stream paired to it, the nine that do not fit with what the bag has instead ("nothing named exterior_image_1_left (the dataset's cameras: /camera/color/image_raw)"), and data's suggestions (`… --map images.exterior_image_1_left=KEY`, `tt robotics spec --recorded …`) (`686-ui-real-does-not-fit-{light,dark}.png`) |
| `lerobot-v21-mismatch` | the same "FAILED" card | "DOES NOT FIT …": six fields (a missing camera, a 96x72 frame, a missing state group, widths 7 vs 6, a missing action group) |
| X-VLA's Check tab, an observation without cameras | the card and its lines (qa F2's fix) | the card ("The observation was not sent.") and the CheckResult again: "CHECK FAILED", "your observation, not sent", the table of wrong fields (`683-ui-real-check-result-kept-light.png`) |

Console errors: none.

## Found by using it, fixed

The first real run (21:57) still showed "Failed" with no report, though the job's result held the whole
ValidationReport (`GET /api/jobs`). The socket's `error` event marked the job the page already held as failed with its
result still empty, the job view reported that once, and the snapshot with the result that came after was ignored.
The feed now fetches the job after an error event, and the job view reports a finished job again when its result
arrives late (`reportFinish`, unit tested) (`5bf76a3`). The suggestions also carried the card's "Run it again": actions
are filtered by kind now, and data slice 2's `suggest` (--map pairs by the closest unused names) shows when it has any
(`8d949ec`). Re-run at 22:00: as in the table.

The mock follows `23e769f` (failed check and validate jobs keep their result) and keeps main's earlier `{}` behind a
switch, tested both ways (`47164fa`, `0a9cd6d`).
