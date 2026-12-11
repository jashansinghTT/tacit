# Status: policy

State: done
Updated: 2026-12-10 23:50 UTC

## Works

- Slice 1 merged (39dee2d): policy-server contract, schemas, fixtures, reference server, spec/check/bench, API.
- Slice 2 merged (99064a9 on main). Re-open qa F15 merged as be98b71 (lead, 23:13Z: backend 589/1, contract 96; the
  printed `tt robotics check --recorded DIR` exits 0 on X-VLA's recording). v3/policy fast-forwarded to main: nothing
  of mine is waiting to be merged.
- GR00T N1.5, N1.6, N1.7: none starts on this box (stall at load; stopped through tt); bundles-on-qb2.md.
- X-VLA on chip 3 at http://127.0.0.1:20000 (served from ui's Models page 20:17:18Z; restored by train in its
  --take-chips window, check passes again at 21:40Z; re-served by qa via tt robotics serve 22:49Z, check passes 22:54Z); Spec/Check/Bench
  tabs verified in the browser (evidence/policy/browser-serve-xvla/).
- handoff.md (slices 1 and 2) next to this file.

## Next

Nothing on the card. Reachable by message for follow-ups.
- Train's --take-chips window (v3 D30/D32) on chips 0-3 ran 21:05-21:40Z; I served and stopped nothing during it,
  and used the chips only for read-only /health probes at 21:08Z, while train allowed read-only use. Train reports everything back on the same chips, ports and container names (the llm on chip 2 hung
  once at boot and was stopped and re-served through tt; tt reset chips 2 and 0).
- After "window over", 21:40:41Z from a fresh `bash -l` (team tt): `tt robotics status` lists xvla-base-p150, policy,
  chip 3, ready, :20000; `tt robotics check xvla-base-p150` passes (actions 30x20, finite, client 120.0 / server
  117.4 / device 114.6 ms, as before the window). Evidence: evidence/policy/xvla-after-take-chips.txt; train told.
- 22:10Z core's 676.UI slot on chip 3 (lead's, 22:10-22:30Z): core stops X-VLA and serves it again from the reference
  app's Models page (:8711). I do not use, serve or stop anything on chip 3 until core says "X-VLA back on :20000"
  (acknowledged 22:10Z, with my 20:16Z browser-serve baseline). Core sent no "back" message; its slot ended at
  22:30Z per the lead's schedule.
- 22:44Z ui's window on chip 3 (lead's, until 23:05Z) on the reference app (:8711): Stop X-VLA, a short cart-pole on
  chip 3, Serve X-VLA again, then Bench and one bounded Bench --load from X-VLA's page. I do not use, serve or stop
  anything on chip 3 until ui says "X-VLA back on :20000" (acknowledged 22:45Z). Told ui what --load does on that
  app (tt's TT-Robotics d2c3517 has the guarded load: chip 0 co-host only, one request per model, 15 s stall stop,
  60 s cap, 8 busy processes, ~90 s worst case) and core's D28 conditions (21004 answers first; tell core before and
  after), with my CLI baseline.
- 22:47Z ui: window over; X-VLA served again from the :8711 Models page (ready 22:46:15Z, 23 s); ui's Bench and one
  Bench --load (22:46:25-22:47:12Z, 0 errors) ran from X-VLA's page. 22:47:30Z from a fresh `bash -l`: status lists
  xvla-base-p150, policy, chip 3, ready, :20000; `tt robotics check xvla-base-p150` passes (30x20, finite); client
  392 ms this time because the host was busy (load average 10.8: train's 8 CPU-bound processes and a release build;
  X-VLA's image encoder runs on the host CPU), no leftover --load process; co-host 21000-21004 all answer 200 after
  ui's --load. Evidence: evidence/policy/xvla-after-ui-window.txt.
- 22:49Z qa's slot on chip 3 (lead's, 22:49-23:08Z): first-steps.md as written (tt robotics stop xvla-base-p150, serve
  --device-id 3 --port 20000 dry run then real, spec, check, bench). I do not use, serve or stop anything on chip 3
  until qa says "X-VLA back on :20000" (acknowledged 22:49Z, telling qa that X-VLA's latency follows host CPU load,
  ~115-130 ms quiet vs 392 ms at load 10.8, and that --print's payload for an adapted server is X-VLA's own format,
  with the note about it only in my unmerged 99064a9).
- 22:54Z qa: slot over (22:49-22:54Z), X-VLA served again 22:49:32Z through `tt robotics serve` as first-steps.md says.
  22:54:26Z from a fresh `bash -l`: `tt robotics check http://127.0.0.1:20000` passes (30x20, finite; client
  112.9 / server 111.1 / device 108.8 ms at load average 6.9, so the 392 ms at 22:47Z was host contention). By URL
  so nothing on chips 0-2 was probed. Evidence: evidence/policy/xvla-after-qa-slot.txt.
- 22:56Z qa's chips 0-2 window (lead's, up to 30 min, D29/D31): demo.md from a fresh home (demo down/up, open, status,
  then the stack and the :8711 app back in core's demo home). I do not use, serve or stop anything on chips 0-2 until
  qa says "demo stack back" (that includes `tt robotics status`, which probes every model, and bench --load). Chip 3
  (X-VLA) untouched by qa.
- 23:04Z qa: demo stack back (window 22:54-23:04Z): vision chip 0 (21000-21003), speech chip 1 (21010-21012),
  gpt-oss chip 2 (21020/v1) ready, served again from the demo home; the reference app on :8711 again; X-VLA not
  touched. Read-only at 23:04:39Z: co-host 21000-21003 /health and status port 21004 all 200; bench --load's health
  check sees rfdetr, gaze and vggt healthy. No window open on any chip that I know of.
- 23:41Z qa's final pass part B on chips 0-2 (lead's window, ~20 min, release v2.1.0b1): demo down, then from a
  fresh home the F9 dry run with vision absent, stacks.md as written (dry runs, a fault stack with rollback and
  --keep-going, serve --stack reference cold, stop --stack reference), then demo up again from the demo home.
  I do not use, serve or stop anything on chips 0-2 until qa says "demo stack back" (that includes
  `tt robotics status`, which probes every model, and bench --load). Chip 3 (X-VLA) untouched by qa.
- 23:50Z qa: demo stack back (window 23:41-23:50Z): vision chip 0, speech chip 1, gpt-oss chip 2 served again
  from the demo home with the release (demo up, 3m 12s); the reference app on :8711 (2.1.0b1); X-VLA not touched.
  Read-only at 23:50:10Z: 21000-21004, whisper 21010 /health and tts 21011, music 21012, llm 21020 /v1/models
  all 200 (each on its recipe's health path); :8711 200; X-VLA :20000 /health 200; bench --load's health check
  sees rfdetr, gaze and vggt healthy. Evidence: evidence/policy/after-qa-final-pass.txt. No window open on any
  chip that I know of.

## Blockers

None.

## For the lead

- Chip 3 with X-VLA serving is yours to lend.
- For core (676.UI): the serve job streams no boot progress (log only "Done"; tt runs with --json); the ready text
  shows ".../v1" for a policy endpoint. GET /api/robotics/stacks is 404 on main (ui's ask).
- For core: `tt robotics status` from another home (mine) says "Reference app: not running" while the stack's
  reference app runs at :8711 under demo-home; a user who runs status outside that home will see the same.
- Pre-existing: pre-rename Robot Lab checkpoints ('tacit-bc-chunk-mlp/1') are refused by sim policy.py.

## Needs the user

- Hyunggi Chang: GR00T N1.5, N1.6 and N1.7 stall at load on this box (bundles-on-qb2.md); review/publish the X-VLA
  contract patch (xvla-contract.patch); agree the contract (681.1) and publish it in tt-model-manager docs.
- tt-model-manager: tt model check on a robotics bundle should send /demo's request (683.4, tt-model-check.md).
