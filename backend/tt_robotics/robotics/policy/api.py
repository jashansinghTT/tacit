# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Integrate stage's HTTP API (v3 CONTRACT 3): the web UI's Spec, Check and Bench tabs.

`GET /api/robotics/spec` is an instant read through the same library as `tt robotics spec`. `POST .../check` and
`POST .../bench` start a job that runs the exact `tt robotics check|bench … --json` command the page shows (v3 D11):
`job.cli` is that command, its stderr the job's log, its stdout JSON the job's result (CheckResult, BenchResult).
"""
from __future__ import annotations

import hashlib
import json

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ...commands import render_robotics as render

router = APIRouter(prefix="/api/robotics", tags=["robotics: integrate"])
SERVE_HINT = "tt robotics list, then tt robotics serve MODEL"


def _err(status: int, code: str, message: str, next_step: str | None = None, **detail) -> JSONResponse:
    if next_step:
        detail["next_step"] = next_step
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "detail": detail}})


@router.get("/spec")
def spec(model: str | None = None):
    """What the policy expects and returns, from its /info (the `tt robotics spec --json` shape) + `command`."""
    from .client import Ambiguous, HttpError, NoPolicy, NoTarget, Starting, Unreachable, connect, name_at, starting, target
    from .contract import ContractError
    from .spec import describe

    command = render("spec", model)["command"]
    try:
        url = target(model)
    except NoTarget as e:
        return _err(404, "no_policy", f"No policy to describe: {e}. Pass its URL as `model`.", SERVE_HINT,
                    command=command)
    except Ambiguous as e:
        return _err(409, "ambiguous", str(e), "tt robotics status", command=command, names=e.names)
    except NoPolicy as e:
        return _err(404, "no_policy", str(e), SERVE_HINT, command=command)
    try:
        c = connect(url)
        info = c.info()
    except Unreachable as e:
        if name := starting(url):
            return _err(503, "starting", f"{name} is still starting.", "tt robotics status", evidence=str(e),
                        command=command)
        return _err(502, "unreachable", f"No policy answers at {url}.", "tt robotics status", evidence=str(e),
                    command=command)
    except Starting as e:     # it answers, with a 503 while it loads (the contract allows it)
        return _err(503, "starting", f"{name_at(url) or url} is still starting.", "tt robotics status", evidence=str(e),
                    command=command)
    except HttpError as e:
        return _err(502, "server_error", f"{url} answered {e.path} with HTTP {e.status}.", "tt robotics status",
                    evidence=str(e), command=command)
    except ContractError as e:
        from ...cli.common import doc_url
        return _err(502, "not_on_contract", f"{url} does not follow the policy-server contract.",
                    f"What a policy server must answer: {doc_url('docs/POLICY-SERVER.md')}",
                    errors=[x.to_dict() for x in e.errors], command=command)
    if info.status == "starting":
        return _err(503, "starting", f"{url} is still starting.", "tt robotics status", command=command)
    return {**describe(info, url=url, contract=c.contract).to_dict(), "command": command}


class CheckBody(BaseModel):
    model: str | None = Field(None, description="URL or name; default: the one policy that runs")
    observation: dict | None = Field(None, description="a /predict body; default: the server's /demo request")


class BenchBody(BaseModel):
    model: str | None = None
    n: int = Field(50, ge=1, le=10_000)
    rate_hz: float | None = Field(None, gt=0)
    execute: int | None = Field(None, ge=1)
    control_hz: float | None = Field(None, gt=0)
    load: bool = Field(False, description="also measure under load (perception requests, busy host CPU)")
    observation: dict | None = None


def _observation_file(observation: dict | None) -> str | None:
    """The observation as a file the command reads (named by its content, so the same body is one file)."""
    if observation is None:
        return None
    from ...config import DATA

    data = json.dumps(observation, sort_keys=True).encode()
    path = DATA / "policy" / "observations" / f"{hashlib.sha256(data).hexdigest()[:16]}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(data)
    return str(path)


def _job(kind: str, cmd: dict):
    from ... import jobs

    run_command = getattr(jobs, "run_command", None)
    if run_command is None:                   # the Run stage's runner is not in this build
        return _err(501, "unsupported", "This build cannot run commands as jobs.", cmd["command"],
                    command=cmd["command"])
    job = run_command(cmd["argv"], kind)
    return {"job": job.to_dict() if hasattr(job, "to_dict") else job}


@router.post("/check")
def check(body: CheckBody):
    """Start `tt robotics check [MODEL] [--observation FILE] --json` as a job; its result is a CheckResult."""
    return _job("check", render("check", body.model, observation=_observation_file(body.observation), json=True))


@router.post("/bench")
def bench(body: BenchBody):
    """Start `tt robotics bench [MODEL] -n N [--rate HZ] … --json` as a job; its result is a BenchResult."""
    cmd = render("bench", body.model, requests=body.n, rate=body.rate_hz, execute=body.execute,
                 control_hz=body.control_hz, load=body.load, observation=_observation_file(body.observation),
                 json=True)
    return _job("bench", cmd)
