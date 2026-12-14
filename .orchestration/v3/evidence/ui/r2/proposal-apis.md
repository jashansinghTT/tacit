# ui round 2: the API shapes the pages read (proposals; core and onboard decide, ui follows CONTRACT 3)

## For core: the serve preflight (D39, U3/U6)

`GET /api/robotics/serve/preflight?model=ID[&chips=3][&port=20000]` → 200, an instant read (no chip opened, D17):

```json
{"model": "changh95/xvla-base-p150", "ok": true, "picked": true,
 "chips": [3], "port": 20000,
 "summary": "tt serves it on chip 3, port 20000",
 "holders": [],
 "command": "tt robotics serve changh95/xvla-base-p150"}
```

Refused (a requested chip or port taken, or no free chip):

```json
{"model": "changh95/xvla-base-p150", "ok": false, "reason": "chip_taken | port_taken | no_free_chip",
 "chips": [3], "port": null,
 "holders": [{"chip": 3, "port": 20000, "name": "xvla-base-p150", "model": "changh95/xvla-base-p150",
              "container": "tt-model-xvla-base-p150-default", "kind": "model | claim | process | container",
              "stop": "tt robotics stop xvla-base-p150"}],
 "error": {"cause": "Chip 3 is held by xvla-base-p150", "detail": "…", "actions": [{"label": "…", "kind": "command", "command": "tt robotics stop xvla-base-p150"}]},
 "command": "tt robotics serve changh95/xvla-base-p150"}
```

- `holders[].stop`: the command that frees it, or null for what TT-Robotics must not stop (a process or container tt did
  not start, another run's claim), with the card saying so.
- `POST /serve` refuses the same way before any job (409, `detail` = this document), and a job's result carries
  `preflight` (what it used).

The Serve dialog shows this before Start (Start disabled while `ok` is false, the holder with its command and a Stop
that opens the Stop dialog for it); Models, with no free chip, names what holds each chip with Stop.

## For onboard: the first screen's data (D40, the Models "try this")

`GET /api/robotics/first` → the document `tt robotics --json` prints:

```json
{"running": [{"name": "vision", "chips": [0], "health": "ready"}],
 "app": {"running": true, "url": "http://127.0.0.1:8710", "version": "2.1.0b2", "home": "~/.tt-robotics"},
 "ssh": "ssh -L 8710:127.0.0.1:8710 user@host" ,
 "try": [{"command": "tt robotics list", "why": "what can run on this box"}, …],
 "newcomer": true}
```

`newcomer`: true while nothing the user served through TT-Robotics runs (the rule for "only while nothing of theirs
runs"); Models shows the three `try` commands then, the same ones the terminal shows.
