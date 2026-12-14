# Finding for the bundle's author: gpt-oss's docker healthcheck probes a port the server does not use

Bundle `jashansinghTT/gpt-oss-20b-blackhole-fast` (image `tt-model/gpt-oss-20b-fast:1773301189d9-dp`), container
`tt-model-gpt-oss-20b-blackhole-fast-p150.llm`, serving the reference stack's LLM on chip 2. Read-only, 22:16:41Z
(lead's 22:14Z note; core first saw it in the cold cycle, `cold-cycle.md`). Not TT-Robotics' to change: the
healthcheck is in the image tt-model builds for the bundle.

## What happens

- The image's `HEALTHCHECK` is
  `python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"`
  every 15 s, with a 30-minute start period.
- `tt serve` / `tt-model deploy` run the server on the instance's port inside the container (here 21020: docker
  publishes `21020/tcp`, the `tt.model.port` label is 21020, and `8000/tcp` is not published or listened on).
- So the check can never pass. Docker shows `health: starting` for 30 minutes and then `unhealthy`; at 22:16Z the
  failing streak was 40 (and the container started before 20:45Z showed "(unhealthy)" for 19 hours).
- The server is fine: `GET http://127.0.0.1:21020/health` answers 200 (22:16:41Z), `/v1/models` lists
  `openai/gpt-oss-20b` (lead, 22:14Z).

## Who sees it

- `docker ps` and anything that reads docker's health (an orchestrator restarting "unhealthy" containers would
  restart a working server every time).
- Not TT-Robotics: `tt robotics status`, `demo status`, the Models page and the Box page never read docker's health
  field. They probe each model's endpoint themselves (`robotics/running.py`: "Health is probed here, never taken from
  docker's health field"; `board.py` reads only docker's `State.Running` and `State.StartedAt`). They show the LLM
  `ready`.

## Suggested fix (for the bundle / tt-model packaging)

The check should probe the port the server was started on, not the manifest's default (8000). Two ways:

- The image's healthcheck reads the port from the environment the launcher sets (e.g. a `PORT`/`TT_MODEL_PORT`
  variable the server command also uses), or probes the server through a fixed in-container path that does not depend
  on `--port`.
- `tt-model serve` / `deploy` pass `--health-cmd` to `docker run` with the instance's port when it differs from the
  manifest's.

The other containers on the box do not show this: the vision and speech co-hosts and X-VLA have no docker
healthcheck at all (checked 22:17Z).
