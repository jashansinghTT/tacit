# Slice 1 evidence: packaging and paths

Commit: 53efb04 on v2/app, 2026-11-30T17:01:37Z

## Wheel
```
$ uv build --wheel -o /tmp/tacit-app-wheel
10605186 /tmp/tacit-app-wheel/tacit-2.0.0b1-py3-none-any.whl
tacit/_web/index.html True
tacit/_recipes/default.toml True
tacit/_vision/ True
tacit/_menagerie/franka_emika_panda/panda.xml True
tacit/cli/__init__.py True
tacit_sim/scene.py True
240 files
```

## Isolated uv tool install (UV_TOOL_DIR/UV_TOOL_BIN_DIR under ~/.cache/tacit-v2-app/tool-test)
```
$ uv tool install --python 3.12 'tacit-2.0.0b1-py3-none-any.whl[robot]'
 + websockets==17.4
Installed 1 executable: tacit
warning: `/home/jashan/.cache/tacit-v2-app/tool-test/bin` is not on your PATH. To use installed tools, run `export PATH="/home/jashan/.cache/tacit-v2-app/tool-test/bin:$PATH"` or `uv tool update-shell`.
$ tacit --version
tacit 2.0.0b1
```

## `tacit serve` from the installed tool (TACIT_HOME scratch, port 18711)
```
$ curl /api/health
{"ok":true,"version":"2.0.0b1","home":"/home/jashan/.cache/tacit-v2-app/tool-test/home","recipe":"default","pid":2033268}
GET / 200 text/html; charset=utf-8
GET /skills 200 text/html; charset=utf-8
GET /assets/index-z4gNBAdf.js 200 text/javascript; charset=utf-8
GET /sim/scene.json 200 application/json
GET /api/robot/scene 200 application/json
$ cat $TACIT_HOME/run/app.json
{
  "pid": 2033268,
  "host": "127.0.0.1",
  "port": 18711,
  "url": "http://127.0.0.1:18711",
  "home": "/home/jashan/.cache/tacit-v2-app/tool-test/home",
  "version": "2.0.0b1",
  "started_at": 1796058099.9354808,
  "log": "/home/jashan/.cache/tacit-v2-app/tool-test/home/logs/app.log"
}
$ kill -TERM <pid>; ls $TACIT_HOME/run
(empty: app.json removed on shutdown)
```

## Tests
```
$ .venv/bin/python -m pytest backend/tests -q
65 passed
$ cd sim && ../.venv/bin/python -m pytest tests -q
37 passed, 2 skipped
```
