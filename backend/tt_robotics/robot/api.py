# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Robot v2 API (CONTRACT section 3) and the robot side of the pipeline steps (CONTRACT 2c).

Included by `app.py` with one line. The v1 `/api/robot/...` routes are untouched; they are the
`quick` flow of the old Robot Lab.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, JSONResponse

from .. import jobs
from ..commands import render
from ..storage import BadId, check_id, load_skill, read_json
from . import deploy, runs, stages
from .stages import LANE
from .lab import program_for, sim



def _recover_on_startup() -> None:
    """Artifacts left queued or running by a restart are marked failed (their jobs are gone)."""
    runs.mark_interrupted()


router = APIRouter(prefix="/api/v2/robot", tags=["robot v2"], on_startup=[_recover_on_startup],
                   on_shutdown=[deploy.stop_on_shutdown])

SPLIT_NAMES = {"val": "val", "test_id": "test_id", "test-id": "test_id", "test_ood": "test_ood",
               "test-ood": "test_ood"}
EXPORT_FORMATS = ("lerobot", "lerobot-v21", "gr00t", "mcap", "onnx", "npz")
EXPORTS_LATER = {"gr00t": "GR00T v2.1 + modality.json comes with the GR00T baseline"}
RUN_FORMATS = ("onnx",)          # exported from a training run; the others from a dataset
HUMAN_FORMATS = ("lerobot", "lerobot-v21", "mcap")   # a skill: the expert's own demonstration (research S0)


# ------------------------------------------------------------------------------------------ errors

def _err(status: int, code: str, message: str, detail: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "detail": detail or {}}})


def _unsupported(message: str, next_step: str) -> JSONResponse:
    return _err(501, "unsupported", message, {"next_step": next_step})


def processed(skill: dict | None) -> bool:
    """Step 01 is done: the video is a skill with its own robot program (DECISIONS 34)."""
    return bool(skill) and skill.get("status") == "ready"


def _not_ready(skill_id: str) -> JSONResponse | None:
    """409 skill_not_ready unless the skill is processed: a robot number must be about the plant's own task,
    never a placeholder program."""
    if processed(load_skill(skill_id)):
        return None
    cmd = render("skill process", skill_id)["command"]
    return _err(409, "skill_not_ready", f"Not processed yet; run {cmd}", {"next_step": cmd})


def _skill(skill_id: str) -> dict | None:
    try:
        check_id(skill_id)
    except BadId:
        return None
    return load_skill(skill_id)


async def _body(request: Request) -> dict:
    try:
        b = await request.json()
    except Exception:  # noqa: BLE001 - empty or invalid body = defaults
        return {}
    return b if isinstance(b, dict) else {}


def _int(body: dict, key: str, default: int, lo: int, hi: int) -> int:
    v = body.get(key, default)
    try:
        v = int(v)
    except (TypeError, ValueError) as e:
        raise ValueError(f"{key} must be an integer") from e
    if not lo <= v <= hi:
        raise ValueError(f"{key} must be between {lo} and {hi}")
    return v


def _busy(skill_id: str, kind: str):
    j = jobs.active_for(skill_id, kind)
    return j.id if j else None


def _job_cli(skill_id: str, key: str, params: dict, fallback: dict) -> dict:
    """The job's command, rendered by the step preview (`steps.preview` -> `tt_robotics.commands`), so a step run
    from its panel shows exactly the command the panel showed. `fallback` only when no command can be
    rendered at all (the preview raised or a positional is unknown)."""
    try:
        from .. import steps
        out = steps.preview(skill_id, key, {k: v for k, v in params.items() if v is not None})
    except Exception:  # noqa: BLE001 - a command is shown either way
        return fallback
    return {"command": out["command"], "argv": out["argv"]} if out.get("command") else fallback


# ------------------------------------------------------------------------------------------ artifacts

@router.get("/datasets/{dataset_id}")
async def get_dataset(dataset_id: str):
    return _artifact(dataset_id, "ds")


@router.get("/runs/{run_id}")
async def get_run(run_id: str):
    return _artifact(run_id, "tr")


@router.get("/runs/{run_id}/metrics")
async def get_run_metrics(run_id: str):
    hit = _find(run_id, "tr")
    if hit is None:
        return _err(404, "not_found", f"no training run {run_id}")
    import csv

    path = hit[1] / "metrics.csv"
    rows = []
    if path.exists():
        with path.open() as f:
            for r in csv.DictReader(f):
                rows.append({k: (None if v == "" else float(v) if k not in ("seed", "step", "sim_val_k", "sim_val_n")
                                 else int(float(v))) for k, v in r.items()})
    return {"rows": rows}


@router.get("/evals/{eval_id}")
async def get_eval(eval_id: str):
    return _artifact(eval_id, "ev")


@router.post("/evals/{eval_id}/watch")
async def watch_episode(eval_id: str, request: Request):
    """Re-run one evaluated episode for the arm viewer (DECISIONS 38): the same split, seed, variation,
    observation noise and policy. Stream it from `ws`; the `done` message's `trial` says whether it matches
    the episode's row in episodes.csv."""
    sim()
    from tt_robotics_sim.evaluate import episode_job, read_episodes
    from tt_robotics_sim.task import task_hash

    from . import lab
    body = await _body(request)
    hit = _find(eval_id, "ev")
    if hit is None:
        return _err(404, "not_found", f"no eval {eval_id}")
    skill_id, d = hit
    man = read_json(d / "manifest.json") or {}
    if man.get("status") != "done" or not (d / "episodes.csv").exists():
        return _err(409, "not_ready", f"{eval_id} is not done")
    if (refused := _not_ready(skill_id)):
        return refused
    split, arm = SPLIT_NAMES.get(str(body.get("split") or "test_id")), str(body.get("arm") or "target")
    try:
        seed = int(body.get("seed"))
    except (TypeError, ValueError):
        return _err(400, "bad_request", "seed must be the episode's seed (a whole number, from episodes.csv)")
    row = next((r for r in read_episodes(d) if (r["split"], r["seed"], r["arm"]) == (split, seed, arm)), None)
    if row is None:
        return _err(400, "bad_request", f"{eval_id} has no {arm} episode on {split} with seed {seed}")
    spec = read_json(d / "task.json")
    if spec is None:          # an eval from before task.json was kept: the current task, if it is the same one
        spec = stages.get_task(skill_id)
        if task_hash(spec) != man.get("task_hash"):
            return _err(409, "not_ready", f"the task changed since {eval_id}, so a replay would not be the evaluated "
                                          "trial; evaluate again to watch its episodes")
    try:
        job = episode_job(spec, stages.target_path(man["target"] if arm == "target" else man.get("baseline")),
                          split, seed, arm)
    except ValueError as e:
        return _err(409, "not_ready", f"cannot replay {eval_id}: {e}")
    rid = lab.watch(skill_id, eval_id, job, row, realtime=bool(body.get("realtime", True)))
    return {"run_id": rid, "ws": f"/ws/robot/{rid}", "episode": row}


@router.get("/exports/{export_id}")
async def get_export(export_id: str):
    return _artifact(export_id, "ex")


@router.get("/artifacts/{art_id}/download")
async def download(art_id: str, file: str | None = None):
    try:
        hit = runs.find(art_id)
    except (BadId, KeyError):
        hit = None
    if hit is None:
        return _err(404, "not_found", f"no artifact {art_id}")
    d = hit[1]
    if file:
        p = (d / file).resolve()
        if d.resolve() not in p.parents or not p.is_file():
            return _err(404, "not_found", f"{art_id} has no file {file}")
        return FileResponse(p, filename=p.name)
    kind = runs.kind_of(art_id)
    if kind == "tr" and (d / "best.pt").exists():
        return FileResponse(d / "best.pt", filename=f"{art_id}-best.pt")
    root = {"ds": d / "lerobot", "ex": d / "files"}.get(kind, d)
    if not root.exists():
        return _err(409, "not_ready", f"{art_id} has nothing to download yet")
    import shutil

    tmp = Path(tempfile.mkdtemp(prefix="tt-robotics-dl-"))
    zpath = shutil.make_archive(str(tmp / art_id), "zip", root_dir=root)
    return FileResponse(zpath, filename=f"{art_id}.zip", media_type="application/zip")


def _find(art_id: str, prefix: str):
    try:
        if runs.kind_of(art_id) != prefix:
            return None
        return runs.find(art_id)
    except (BadId, KeyError):
        return None


def _artifact(art_id: str, prefix: str):
    hit = _find(art_id, prefix)
    if hit is None:
        return _err(404, "not_found", f"no {runs.KINDS[prefix][:-1]} {art_id}")
    return read_json(hit[1] / "manifest.json")


# ------------------------------------------------------------------------------------------ creation

@router.post("/datasets/{dataset_id}/train")
async def train(dataset_id: str, request: Request):
    sim()
    from tt_robotics_sim.control import Unsupported
    from tt_robotics_sim.presets import preset
    from tt_robotics_sim.train import TrainConfig

    hit = _find(dataset_id, "ds")
    if hit is None:
        return _err(404, "not_found", f"no dataset {dataset_id}")
    skill_id, ds_dir = hit
    if (refused := _not_ready(skill_id)):
        return refused
    ds = read_json(ds_dir / "manifest.json") or {}
    if ds.get("status") != "done":
        return _err(409, "not_ready", f"dataset {dataset_id} is {ds.get('status')}; train when it is done")
    body = await _body(request)
    try:
        p = preset(body.get("preset"))["train"]
        seeds = _int(body, "seeds", p["seeds"], 1, 8)
        cfg_kw = {"steps": _int(body, "steps", p["steps"], 1, 1_000_000), "seeds": tuple(range(seeds)),
                  "sim_val_every": p["sim_val_every"], "sim_val_episodes": p["sim_val_episodes"],
                  "policy": "bc-mlp" if ds.get("observation", "privileged") == "privileged" else "bc-mlp-noisy"}
        for k in stages.TRAIN_KEYS:
            if body.get(k) is not None:
                conv = {"policy": str, "device": str, "lr": float}.get(k, int)
                try:
                    cfg_kw[k] = conv(body[k])
                except (TypeError, ValueError) as e:
                    raise ValueError(f"{k} must be {conv.__name__}") from e
        if body.get("dagger") is not None:
            cfg_kw["dagger"] = _int(body, "dagger", 0, 0, 10)
        if body.get("dagger_episodes") is not None:
            cfg_kw["dagger_episodes"] = _int(body, "dagger_episodes", 200, 2, 5000)
        if body.get("dagger_steps") is not None:
            cfg_kw["dagger_steps"] = _int(body, "dagger_steps", 5000, 1, 200_000)
        cfg = TrainConfig(**cfg_kw).checked()
    except Unsupported as e:
        return _unsupported(str(e), e.next_step)
    except ValueError as e:
        return _err(400, "bad_request", str(e))
    run_id, d, _ = runs.create("tr", skill_id, dataset_id=dataset_id, policy=cfg.policy, config=cfg.to_json(),
                               device=cfg.device, seeds=list(cfg.seeds), preset=body.get("preset") or "realistic")
    job = jobs.create("train_v2", skill_id, [{"name": "train", "label": "Train the policy"}],
                      cli=_job_cli(skill_id, "train", {**body, "dataset_id": dataset_id},
                                   render("train", dataset_id, steps=cfg.steps, seeds=len(cfg.seeds))))
    runs.update(d, job_id=job.id)
    jobs.run(job, lambda j: stages.train_run(j, skill_id, ds_dir, run_id, d, cfg), lane=LANE)
    return {"job_id": job.id, "run_id": run_id}


@router.post("/evals")
async def create_eval(request: Request):
    sim()
    from tt_robotics_sim.presets import preset

    body = await _body(request)
    skill_id = body.get("skill_id")
    if not skill_id or not _skill(skill_id):
        return _err(404, "not_found", f"no skill {skill_id}")
    if (refused := _not_ready(skill_id)):
        return refused
    target = str(body.get("target") or "")
    baseline = body.get("baseline")
    for t in (target, baseline):
        if t in ("gr00t", "replay"):
            return _unsupported(f"{t} evaluation through v2 lands with M3",
                                "evaluate a trained run or scripted; GR00T and replay still run from the v1 Robot Lab")
    try:
        p = preset(body.get("preset"))["eval"]
        splits = [SPLIT_NAMES.get(str(s)) for s in (body.get("splits") or p["splits"])]
        if None in splits or not splits:
            raise ValueError("splits must be among val, test_id, test_ood")
        episodes = _int(body, "episodes", p["episodes"], 1, 1000)
        workers = _int(body, "workers", 6, 1, 8)
        if not target:
            raise ValueError("target is required: a run id or scripted")
        stages.target_path(target)
        if baseline:
            stages.target_path(str(baseline))
        if "test_ood" in splits and not (stages.get_task(skill_id).get("randomisation") or {}).get("ood"):
            raise ValueError("this task has no held-out (test_ood) variation yet; evaluate test_id")
    except ValueError as e:
        return _err(400, "bad_request", str(e))
    eval_id, d, _ = runs.create("ev", skill_id, target=target, baseline=baseline, splits_requested=splits,
                                episodes=episodes)
    job = jobs.create("eval", skill_id, [{"name": "evaluate", "label": "Evaluate in simulation"}],
                      cli=_job_cli(skill_id, "eval", body,
                                   render("eval", target, skill=skill_id, split=[s.replace("_", "-") for s in splits],
                                          episodes=episodes, baseline=baseline)))
    runs.update(d, job_id=job.id)
    jobs.run(job, lambda j: stages.eval_run(j, skill_id, eval_id, d, target, baseline, splits, episodes, workers),
             lane=LANE)
    return {"job_id": job.id, "eval_id": eval_id}


@router.post("/exports")
async def create_export(request: Request):
    sim()
    body = await _body(request)
    source = str(body.get("source") or "")
    fmt = body.get("format") or "lerobot"
    if fmt not in EXPORT_FORMATS:
        return _err(400, "bad_request", f"format must be one of {', '.join(EXPORT_FORMATS)}")
    if fmt in EXPORTS_LATER:
        return _unsupported(f"--format {fmt} is not available yet ({EXPORTS_LATER[fmt]})",
                            "export lerobot (v3.0), lerobot-v21, mcap or npz")
    if source.startswith("sk_"):
        return _export_demonstration(body, source, fmt)
    if body.get("include_video"):
        return _unsupported("simulation datasets have no video yet (cameras are off by default)",
                            "export without include_video")
    kind = "tr" if fmt in RUN_FORMATS else "ds"
    hit = _find(source, kind)
    if hit is None:
        what = "training run" if kind == "tr" else "dataset"
        return _err(404 if source.startswith(kind + "_") else 400, "not_found" if source.startswith(kind + "_") else "bad_request",
                    f"no {what} {source}" if source.startswith(kind + "_") else f"--format {fmt} exports a {what} ({kind}_...)")
    skill_id, src_dir = hit
    # Only a well-formed request for a real source gets here, so a missing package is the one thing wrong (501);
    # a malformed request is 400 whatever is installed.
    import importlib.util
    need = {"onnx": "onnx", "mcap": "mcap_ros2"}.get(fmt)
    if need and importlib.util.find_spec(need) is None:
        return _unsupported(f"--format {fmt} needs the {need} package, which is not installed here",
                            "install TT-Robotics' robot extra, or export lerobot (v3.0), lerobot-v21 or npz")
    if (refused := _not_ready(skill_id)):
        return refused
    # Every dataset and policy derives from the expert's demonstration (its program): exporting it needs
    # their consent to share motion data (CONTRACT 2b; 409 consent_required otherwise).
    from .. import people
    people.require_consent(load_skill(skill_id) or {"id": skill_id})
    if (read_json(src_dir / "manifest.json") or {}).get("status") != "done":
        return _err(409, "not_ready", f"{source} is not done")
    export_id, d, _ = runs.create("ex", skill_id, source=source, format=fmt)
    job = jobs.create("export", skill_id, [{"name": "export", "label": f"Export as {fmt}"}],
                      cli=_job_cli(skill_id, "export", body, render("export", source, format=fmt)))
    runs.update(d, job_id=job.id)
    jobs.run(job, lambda j: stages.export_run(j, skill_id, export_id, d, source, fmt), lane=LANE)
    return {"job_id": job.id, "export_id": export_id}


def _export_demonstration(body: dict, skill_id: str, fmt: str) -> JSONResponse | dict:
    """A skill as the expert's own demonstration: their hands, gaze, the objects and the steps (no video)."""
    if fmt not in HUMAN_FORMATS:
        return _err(400, "bad_request", f"a skill (the expert's own demonstration) exports as {', '.join(HUMAN_FORMATS)}, "
                                        f"not {fmt}")
    skill = _skill(skill_id)
    if skill is None:
        return _err(404, "not_found", f"no skill {skill_id}")
    import importlib.util
    if fmt == "mcap" and importlib.util.find_spec("mcap_ros2") is None:
        return _unsupported("--format mcap needs the mcap_ros2 package, which is not installed here",
                            "install TT-Robotics' robot extra, or export lerobot (v3.0) or lerobot-v21")
    if body.get("include_video"):
        return _unsupported("the demonstration exports without its video for now (the video stays on the box)",
                            "export without include_video: the hands, gaze, objects and steps")
    if (refused := _not_ready(skill_id)):
        return refused
    from .. import people
    from ..storage import twin_path
    people.require_consent(skill)
    if not twin_path(skill_id).exists():
        cmd = render("skill process", skill_id)["command"]
        return _err(409, "not_ready", f"{skill_id} has no 3D twin, so there is no motion to export; run {cmd}",
                    {"next_step": cmd})
    export_id, d, _ = runs.create("ex", skill_id, source=skill_id, format=fmt)
    job = jobs.create("export", skill_id, [{"name": "export", "label": f"Export the demonstration as {fmt}"}],
                      cli=_job_cli(skill_id, "export", body, render("export", skill_id, format=fmt)))
    runs.update(d, job_id=job.id)
    jobs.run(job, lambda j: stages.export_run(j, skill_id, export_id, d, skill_id, fmt), lane=LANE)
    return {"job_id": job.id, "export_id": export_id}


@router.post("/deploy")
async def deploy_start(request: Request):
    body = await _body(request)
    run_id = str(body.get("run_id") or "")
    target = body.get("target") or "cpu"
    if target != "cpu":
        return _unsupported(f"serving on {target} is not available yet",
                            "serve on the CPU (target cpu); GR00T already serves on chip 3 through tt")
    try:
        port = _int(body, "port", deploy.PORT, 1024, 65535)
        if _find(run_id, "tr") is None:
            raise ValueError(f"no training run {run_id}")
    except ValueError as e:
        return _err(400, "bad_request", str(e))
    skill_id = runs.find(run_id)[0]
    if (refused := _not_ready(skill_id)):
        return refused
    job = jobs.create("deploy", skill_id, [{"name": "start", "label": "Start the policy server and check it"}],
                      cli=_job_cli(skill_id, "deploy", body, render("deploy", run_id, port=port if port != deploy.PORT else None)))
    jobs.run(job, lambda j: stages.deploy_run(j, run_id, port))
    return {"job_id": job.id}


@router.get("/deploy")
async def deploy_get():
    return deploy.public(deploy.current())


@router.delete("/deploy")
async def deploy_stop():
    return deploy.public(deploy.stop_deployment())


@router.post("/deploy/soak")
async def deploy_soak(request: Request):
    body = await _body(request)
    st = deploy.current()
    if not st or not st.get("healthy"):
        return _err(409, "not_ready", "nothing healthy is deployed; deploy a run first")
    try:
        minutes = float(body.get("minutes", 30))
        if not 0.05 <= minutes <= 24 * 60:
            raise ValueError("minutes must be between 0.05 and 1440")
    except (TypeError, ValueError) as e:
        return _err(400, "bad_request", str(e))
    if (refused := _not_ready(st["skill_id"])):
        return refused
    job = jobs.create("soak", st["skill_id"], [{"name": "soak", "label": "Closed-loop soak against the server"}],
                      cli=_job_cli(st["skill_id"], "deploy", {"run_id": st["run_id"], "soak": f"{minutes:g}m"},
                                   render("deploy", st["run_id"], soak=f"{minutes:g}m")))
    jobs.run(job, lambda j: stages.soak_run(j, st, minutes))
    return {"job_id": job.id}


# ------------------------------------------------------------------------------------------ per skill

@router.get("/{skill_id}")
async def overview(skill_id: str):
    sk = _skill(skill_id)
    if not sk:
        return _err(404, "not_found", f"no skill {skill_id}")
    sim()
    from tt_robotics_sim import task as T
    from tt_robotics_sim.presets import PRESETS

    spec = stages.get_task(skill_id)
    return {"skill_id": skill_id, "program": program_for(sk),
            "task": {"spec": spec, "hash": T.task_hash(spec), "summary": T.summary(spec),
                     "saved": (runs.robot_root(skill_id) / "task.json").exists(),
                     "check": read_json(runs.robot_root(skill_id) / "task_check.json")},
            "datasets": runs.listing(skill_id, "ds"), "runs": runs.listing(skill_id, "tr"),
            "evals": runs.listing(skill_id, "ev"), "exports": runs.listing(skill_id, "ex"),
            "deploy": None, "presets": PRESETS}


@router.get("/{skill_id}/task")
async def get_task(skill_id: str):
    if not _skill(skill_id):
        return _err(404, "not_found", f"no skill {skill_id}")
    return stages.get_task(skill_id)


@router.put("/{skill_id}/task")
async def put_task(skill_id: str, request: Request):
    if not _skill(skill_id):
        return _err(404, "not_found", f"no skill {skill_id}")
    if (refused := _not_ready(skill_id)):
        return refused
    sim()
    from tt_robotics_sim.task import TaskError

    try:
        return stages.put_task(skill_id, await _body(request))
    except TaskError as e:
        return _err(400, "bad_task", str(e))


@router.post("/{skill_id}/task/check")
async def task_check(skill_id: str, request: Request):
    if not _skill(skill_id):
        return _err(404, "not_found", f"no skill {skill_id}")
    if (refused := _not_ready(skill_id)):
        return refused
    sim()
    body = await _body(request)
    try:
        episodes = _int(body, "episodes", 20, 1, 200)
    except ValueError as e:
        return _err(400, "bad_request", str(e))
    if (busy := _busy(skill_id, "task_check")):
        return {"job_id": busy}
    job = jobs.create("task_check", skill_id, [{"name": "check", "label": "Scripted expert per split"}],
                      cli=_job_cli(skill_id, "task", body, render("task check", skill_id, episodes=episodes if episodes != 20 else None)))
    jobs.run(job, lambda j: stages.task_check(j, skill_id, episodes), lane=LANE)
    return {"job_id": job.id}


@router.post("/{skill_id}/datasets")
async def create_dataset(skill_id: str, request: Request):
    if not _skill(skill_id):
        return _err(404, "not_found", f"no skill {skill_id}")
    if (refused := _not_ready(skill_id)):
        return refused
    sim()
    from tt_robotics_sim.presets import preset

    body = await _body(request)
    try:
        p = preset(body.get("preset"))["dataset"]
        episodes = _int(body, "episodes", p["episodes"], 2, 20_000)
        workers = _int(body, "workers", 6, 1, 8)
        seed = _int(body, "seed", 0, 0, 98)
        source = body.get("source") or "scripted"
        if source not in ("scripted", "human", "mix"):
            raise ValueError("source must be scripted, human or mix")
        if body.get("cameras"):
            return _unsupported("camera datasets land with M2 (software rendering here is slow)",
                                "build a state-only dataset (no cameras)")
    except ValueError as e:
        return _err(400, "bad_request", str(e))
    spec = stages.get_task(skill_id)
    from tt_robotics_sim.task import task_hash

    human = None
    if source != "scripted":          # generated from the expert's own motion: their twin must give a source
        from tt_robotics_sim.mimic import NoSource, source_from_skill

        from ..storage import tracks_path, twin_path
        twin = read_json(twin_path(skill_id))
        if not twin or not twin.get("frames"):
            cmd = render("skill process", skill_id)["command"]
            return _err(409, "not_ready", f"{skill_id} has no 3D twin, so there is no motion to learn from; run {cmd}",
                        {"next_step": cmd})
        try:
            human = source_from_skill(load_skill(skill_id), read_json(tracks_path(skill_id)), twin, spec["program"])
        except NoSource as e:
            return _err(409, "not_ready", f"cannot generate from the expert's motion: {e}",
                        {"next_step": render("dataset build", skill_id, source="scripted")["command"]})

    ds_id, d, _ = runs.create("ds", skill_id, task_hash=task_hash(spec), episodes=episodes, source=source, seed=seed,
                              preset=body.get("preset") or "realistic")
    job = jobs.create("dataset", skill_id, [{"name": "generate", "label": "Generate demonstrations"},
                                            {"name": "validate", "label": "Validate the LeRobot dataset"}],
                      cli=_job_cli(skill_id, "dataset", body,
                                   render("dataset build", skill_id, preset=body.get("preset"),
                                          episodes=episodes if episodes != p["episodes"] else None,
                                          source=source if source != "scripted" else None)))
    runs.update(d, job_id=job.id)
    jobs.run(job, lambda j: stages.build_dataset(j, skill_id, ds_id, d, episodes, seed, workers, source, human),
             lane=LANE)
    return {"job_id": job.id, "dataset_id": ds_id}


# ------------------------------------------------------------------------------------------ pipeline (CONTRACT 2c)

def _status(m: dict | None) -> str:
    if not m:
        return "idle"
    s = m.get("status", "idle")
    return s if s in ("queued", "running", "done", "failed", "cancelled") else ("running" if s == "cancelling" else "idle")


def pipeline_state(skill_id: str) -> dict[str, dict]:
    """Each robot step's status, job, summary, CLI arguments and run call, for the app's pipeline view."""
    from tt_robotics_sim import stats as S
    from tt_robotics_sim.presets import PRESETS

    q = PRESETS["realistic"]
    if not processed(load_skill(skill_id)):
        # DECISIONS 34: nothing robot-side runs on a placeholder program; the steps wait for step 01.
        return {k: {"status": "waiting", "job_id": None, "summary": "Needs 01: process the video", "runs_on": "cpu",
                    "cli": None, "run": None} for k in ("task", "dataset", "train", "eval", "export", "deploy")}
    ds = runs.newest(skill_id, "ds")
    ds_done = runs.newest(skill_id, "ds", "done")
    tr = runs.newest(skill_id, "tr")
    tr_done = runs.newest(skill_id, "tr", "done")
    ev = runs.newest(skill_id, "ev")
    ex = runs.newest(skill_id, "ex")
    chk = read_json(runs.robot_root(skill_id) / "task_check.json")
    active = jobs.active_for(skill_id, "task_check")
    out: dict[str, dict] = {}

    out["task"] = {
        "status": "running" if active else ("done" if chk and chk.get("ok") else "failed" if chk else "idle"),
        "job_id": active.id if active else (chk or {}).get("job_id"),
        "summary": (f"expert on train {S.fmt_rate(chk['splits']['train'])}" if chk and "train" in chk.get("splits", {})
                    else ""),
        "runs_on": "cpu",
        "cli": {"verb": "task check", "args": [skill_id], "opts": {}},
        "run": {"method": "POST", "path": f"/api/v2/robot/{skill_id}/task/check", "params": {"episodes": 20}},
    }
    out["dataset"] = {
        "status": _status(ds), "job_id": (ds or {}).get("job_id"),
        "summary": (f"{ds['kept']}/{ds['episodes']} episodes kept, {ds['frames']:,} frames, LeRobot v3 "
                    f"{'validated' if ds.get('lerobot_validated') else 'not validated'}" if ds and "kept" in ds else ""),
        "runs_on": "cpu",
        "cli": {"verb": "dataset build", "args": [skill_id], "opts": {"preset": "realistic"}},
        "run": {"method": "POST", "path": f"/api/v2/robot/{skill_id}/datasets",
                "params": {"preset": "realistic", "episodes": q["dataset"]["episodes"], "source": "scripted",
                           "workers": 6, "seed": 0}},
    }
    # A step whose input does not exist yet has no command (a placeholder cannot be copied and run).
    out["train"] = {
        "status": _status(tr), "job_id": (tr or {}).get("job_id"),
        "summary": (f"best seed {tr['best']['seed']} @ step {tr['best']['step']}"
                    + (f", sim-val {S.fmt_rate(tr['best']['sim_val'])}" if tr["best"].get("sim_val") else "")
                    if tr and tr.get("best") else "" if ds_done else "Build a dataset first"),
        "runs_on": "cpu",
        "cli": ({"verb": "train", "args": [ds_done["id"]],
                 "opts": {"steps": q["train"]["steps"], "seeds": q["train"]["seeds"]}} if ds_done else None),
        "run": ({"method": "POST", "path": f"/api/v2/robot/datasets/{ds_done['id']}/train",
                 "params": {"preset": "realistic", "steps": q["train"]["steps"], "seeds": q["train"]["seeds"],
                            "policy": "bc-mlp" if ds_done.get("observation", "privileged") == "privileged"
                            else "bc-mlp-noisy", "device": "cpu"}}
                if ds_done else None),
    }
    splits = q["eval"]["splits"]
    out["eval"] = {
        "status": _status(ev), "job_id": (ev or {}).get("job_id"),
        "summary": ("; ".join(f"{s['name']} {S.fmt_rate(s)}" for s in ev.get("splits", [])) if ev and ev.get("splits")
                    else "" if tr_done else "Train a policy first"),
        "runs_on": "cpu",
        "cli": ({"verb": "eval", "args": [tr_done["id"]],
                 "opts": {"skill": skill_id, "split": [s.replace("_", "-") for s in splits],
                          "episodes": q["eval"]["episodes"], "baseline": "scripted"}} if tr_done else None),
        "run": ({"method": "POST", "path": "/api/v2/robot/evals",
                 "params": {"skill_id": skill_id, "target": tr_done["id"], "splits": splits,
                            "episodes": q["eval"]["episodes"], "workers": 6, "baseline": "scripted"}}
                if tr_done else None),
    }
    out["export"] = {
        "status": _status(ex), "job_id": (ex or {}).get("job_id"),
        "summary": (f"{ex['format']}: {len(ex.get('files') or [])} files, "
                    f"{'valid' if (ex.get('validation') or {}).get('ok') else 'not validated'}" if ex
                    else "" if ds_done else "Build a dataset first"),
        "runs_on": "cpu",
        "cli": {"verb": "export", "args": [ds_done["id"]], "opts": {"format": "lerobot"}} if ds_done else None,
        "run": ({"method": "POST", "path": "/api/v2/robot/exports", "params": {"source": ds_done["id"], "format": "lerobot"}}
                if ds_done else None),
    }
    dep = deploy.current()
    dep_job = jobs.active_for(skill_id, "deploy") or jobs.active_for(skill_id, "soak")
    mine = dep if dep and dep.get("skill_id") == skill_id else None
    if dep_job:
        dep_status = "running"
    elif mine and mine.get("healthy"):
        dep_status = "done"
    elif mine and mine.get("running") is False and not mine.get("stopped_at"):
        dep_status = "failed"
    else:
        dep_status = "idle"
    soak = (mine or {}).get("soak") or {}
    out["deploy"] = {
        "status": dep_status, "job_id": dep_job.id if dep_job else None,
        "summary": (f"serving {mine['run_id']} at {mine['url']}: parity {mine['parity']['max_abs_err']:.1e}, "
                    f"p50 {mine['latency_ms']['p50']:.2f} ms, p99 {mine['latency_ms']['p99']:.2f} ms"
                    + (f"; soak {soak['seconds'] / 60:.0f} min, {soak['errors']} errors" if soak else "")
                    if mine and mine.get("healthy") and mine.get("parity") else
                    "" if tr_done else "Train a policy first"),
        "runs_on": "cpu",
        "cli": {"verb": "deploy", "args": [tr_done["id"]], "opts": {}} if tr_done else None,
        "run": ({"method": "POST", "path": "/api/v2/robot/deploy",
                 "params": {"run_id": tr_done["id"], "target": "cpu", "port": deploy.PORT}} if tr_done else None),
    }
    return out

