# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""TT-Robotics backend: every endpoint in docs/API.md."""
from __future__ import annotations

import asyncio
import importlib.util
import json
import logging
import os
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import _legacy, commands, failures, jobs, people, reflex, runall, seed, steps
from .box import box_status
from .config import DATA, HOME, MEDIA, SAMPLES, VERSION, WEB_DIST, WEB_PUBLIC, endpoints, ensure_dirs, model_label, recipe_name
from .db import LessonProgress, SkillRow, User, init_db, select, session
from .exchange import market
from .learn import audit, i18n, practice
from .live import capture
from .models import llm, speech
from .models.base import ModelUnavailable
from .pipeline import writer
from .pipeline.process import start_job
from .robot import lab
from .storage import (BadId, check_id, delete_skill, load_skill, media_url, new_id, pointcloud_path, read_json, save_skill, skill_dir,
                      tracks_path, twin_path)

log = logging.getLogger("tt_robotics")
logging.basicConfig(level=os.environ.get("TT_ROBOTICS_LOG", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(title="TT-Robotics", version=VERSION)
_hosts = [h.strip() for h in os.environ.get("TT_ROBOTICS_ALLOWED_HOSTS", "127.0.0.1,localhost,[::1],testserver").split(",") if h.strip()]
app.add_middleware(TrustedHostMiddleware, allowed_hosts=_hosts)
app.add_middleware(_legacy.LegacyUserHeader)   # X-Tacit-User, from clients that predate the rename


def err(status: int, code: str, message: str, detail: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "detail": detail or {}}})


@app.exception_handler(ModelUnavailable)
async def _model_unavailable(_: Request, e: ModelUnavailable):
    return err(503, "model_unavailable", str(e), {"model": e.endpoint.name, "chip": e.endpoint.chip})


@app.exception_handler(lab.SimUnavailable)
async def _sim_unavailable(_: Request, e: lab.SimUnavailable):
    return err(503, "sim_unavailable", str(e))


@app.exception_handler(BadId)
async def _bad_id(_: Request, e: BadId):
    return err(404, "not_found", str(e))


@app.exception_handler(people.ConsentRequired)
async def _consent_required(_: Request, e: people.ConsentRequired):
    return err(409, "consent_required", str(e), {"skill_id": e.skill_id, "fix": failures.consent_fix(e.skill_id),
                                                 "next_step": commands.render("skill consent", e.skill_id)["command"]})


@app.exception_handler(market.ListingError)
async def _listing_error(_: Request, e: market.ListingError):
    return err(400, "bad_request", str(e))


@app.on_event("startup")
async def _startup() -> None:
    ensure_dirs()
    jobs.read_fault_env()
    init_db()
    seed.seed_users()
    seed.samples()
    interrupted = recover_interrupted_jobs()
    if os.environ.get("TT_ROBOTICS_RESUME_JOBS", "1") == "1":
        for skill_id in interrupted:
            start_job(skill_id)
    if os.environ.get("TT_ROBOTICS_SEED", "1") == "1":
        asyncio.create_task(seed.seed_sample_skills())
    asyncio.create_task(backfill_ready_skills())


async def backfill_ready_skills() -> None:
    """Finish what a restart cut short for ready skills: motion previews, a missing quiz and background narration."""
    from .pipeline import preview
    from .pipeline.process import fill_quiz, narrate_rest, narration_lines
    from .pipeline.writer import shuffled
    from .storage import media_dir
    with session() as s:
        ids = [r.id for r in s.exec(select(SkillRow).where(SkillRow.status == "ready")).all() if not r.test]
    for sid in ids:  # previews first (CPU, fast), then narration (the speech chip, slow)
        sk = load_skill(sid)
        if not sk:
            continue
        if not sk.get("motion_thumb"):
            frames = (read_json(tracks_path(sid)) or {}).get("frames", [])
            mt = await asyncio.to_thread(preview.motion_thumb, frames, media_dir(sid) / "motion.jpg",
                                         (sk.get("steps") or [{}])[0].get("t_start", 0.0) + 1.0 if sk.get("steps") else None)
            if mt:
                sk = load_skill(sid)
                sk["motion_thumb"] = media_url(mt)
                save_skill(sk)
    for sid in ids:
        sk = load_skill(sid)
        if sk and not sk.get("quiz"):
            await fill_quiz(sid, tries=1)
        elif sk and len(sk["quiz"]) > 1 and all(q.get("answer") == 0 for q in sk["quiz"]):  # written before choices were shuffled
            sk["quiz"] = [shuffled(q) for q in sk["quiz"]]
            save_skill(sk)
    for sid in ids:
        sk = load_skill(sid)
        missing = [(k, t) for k, t in narration_lines(sk) if k not in (sk.get("narration") or {})] if sk else []
        if missing:
            await narrate_rest(sid, missing)


def recover_interrupted_jobs() -> list[str]:
    """Jobs that were running when the backend stopped are marked failed (a job being cancelled, cancelled);
    their skills go back to draft. Returns the skills whose processing should be started again."""
    from . import failures
    from .db import JobRow, now
    resume = []
    with session() as s:
        for row in s.exec(select(JobRow).where(JobRow.status.in_(jobs.ACTIVE))).all():
            payload = json.loads(row.payload or "{}")
            if row.status == "cancelling":
                row.status, row.finished_at = "cancelled", now()
                payload.update(status="cancelled", finished_at=row.finished_at)
                row.payload = json.dumps(payload)
                s.add(row)
                continue
            line = jobs.append_line(row.id, failures.INTERRUPTED, "error")   # the log says why it stopped
            for st in payload.get("stages") or []:
                if st.get("name") == row.stage and st.get("status") == "running":
                    st["status"] = "failed"
            card = failures.interrupted(row.id, payload.get("cli"), row.stage, str(jobs.log_path(row.id)),
                                        stages=payload.get("stages"), log_line=line["n"])
            row.status, row.error, row.finished_at = "failed", card["cause"], now()
            payload.update(status="failed", error=card, finished_at=row.finished_at,
                           log_tail=(payload.get("log_tail") or [])[-(jobs.LOG_TAIL - 1):] + [line])
            row.payload = json.dumps(payload)
            s.add(row)
            if row.kind == "process" and row.skill_id:
                resume.append(row.skill_id)
        s.commit()
    for skill_id in resume:
        sk = load_skill(skill_id)
        if sk and sk.get("status") == "processing":
            sk["status"] = "draft"
            save_skill(sk)
    for skill_id in [r for r in resume]:
        if not load_skill(skill_id):
            resume.remove(skill_id)
    with session() as s:
        ids = [r.id for r in s.exec(select(SkillRow)).all()]
    for skill_id in ids:  # a training cut short by the restart must not read "training" forever
        sk = load_skill(skill_id)
        pol = ((sk or {}).get("robot") or {}).get("policy") or {}
        if pol.get("status") == "training":
            sk["robot"]["policy"] = {**pol, "status": "failed", "error": "interrupted by a backend restart"}
            save_skill(sk)
    if resume:
        log.warning("resuming %d interrupted processing jobs: %s", len(resume), resume)
    return resume


MAX_VIDEO_BYTES = 1024 * 1024 * 1024     # 1 GiB
MAX_AUDIO_BYTES = 25 * 1024 * 1024


async def save_upload(f, dst: Path, limit: int) -> Path:
    """Copy an upload to disk in 1 MiB chunks; refuse it (413) past `limit` bytes."""
    size = 0
    part = dst.with_name(dst.name + ".part")
    with part.open("wb") as out:
        while chunk := await f.read(1 << 20):
            size += len(chunk)
            if size > limit:
                out.close()
                part.unlink(missing_ok=True)
                raise HTTPException(413, f"upload is larger than {limit // (1024 * 1024)} MiB")
            out.write(chunk)
    part.replace(dst)
    return dst


async def read_upload(f, limit: int) -> bytes:
    data = await f.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"upload is larger than {limit // (1024 * 1024)} MiB")
    return data


def user_id(x_tt_robotics_user: str | None) -> str:
    return x_tt_robotics_user or "u_maria"


# ------------------------------------------------------------------------------------ system
@app.get("/api/health")
async def health_():
    """Identity and liveness, no model probes: tt and `tt-robotics status` tell this app from another one by `home`;
    `data` is where its skills, jobs and datasets live (absolute)."""
    return {"ok": True, "version": VERSION, "home": str(HOME), "data": str(DATA.absolute()), "recipe": recipe_name(), "pid": os.getpid()}


@app.get("/api/box")
async def box_():
    from .models import vision
    from .models.speech import GATE
    return {**(await box_status()), "speech_queue": GATE.waiting(), "vision_queue": vision.GATE.snapshot(),
            "ps_command": commands.render_tt("model", "ps")["command"]}   # what serves each chip, from a terminal


@app.get("/api/users")
async def users_():
    with session() as s:
        return [u.model_dump() for u in s.exec(select(User)).all()]


@app.get("/api/samples")
async def samples_():
    return seed.samples()


@app.get("/api/music/intro")
async def music_intro():
    """An 8 s instrumental lesson intro made once by MiniMax Music 3 on chip 1 (cached: music holds the
    speech chip for ~50 s, so it is never generated while people are talking to the coach)."""
    p = MEDIA / "music" / "lesson-intro.wav"
    if not p.exists():
        return err(404, "not_found", "no intro music yet")
    return {"audio": media_url(p), "duration": 8.0, "model": "MiniMax Music 3", "chip": endpoints()["music"].chip,
            "credit": "Music generated with MiniMax-Music3"}


@app.get("/api/samples/{sample_id}/verify")
async def sample_verify(sample_id: str, refresh: bool = False):
    """VGGT verification of a sample clip (cached): the Check page compares a real recording with an AI-made one."""
    from .pipeline import geometry
    from .pipeline.video import probe
    sample = next((x for x in seed.samples() if x["id"] == sample_id), None)
    if not sample:
        return err(404, "not_found", f"no sample {sample_id}")
    cache = SAMPLES / f"{sample_id}.verify.json"
    if cache.exists() and not refresh:
        try:
            return json.loads(cache.read_text())
        except json.JSONDecodeError:
            pass  # a half-written cache: compute it again
    video = MEDIA / "samples" / os.path.basename(sample["video"])
    dur = probe(video)["duration"]
    times = geometry.pick_times(dur, 4)
    res, imgs, sb = await geometry.reconstruct(video, times)
    metrics = geometry.consistency(res, [], times)
    _, cloud = geometry.build_twin([], res, times, imgs, (imgs[0].shape[1], imgs[0].shape[0]) if imgs else (1280, 720))
    (MEDIA / "samples" / f"{sample_id}.pointcloud.bin").write_bytes(cloud)
    out = {"sample_id": sample_id, "kind": sample.get("kind"), "status": geometry.verdict(metrics["score"]), "score": metrics["score"],
           "method": "VGGT multi-view consistency", "details": metrics, "times": times,
           "pointcloud": f"/media/samples/{sample_id}.pointcloud.bin", "points": len(cloud) // 24, "served_by": [sb]}
    tmp = cache.with_suffix(".part")
    tmp.write_text(json.dumps(out))
    tmp.replace(cache)
    return out


# ------------------------------------------------------------------------------------ skills
def summary(row: SkillRow) -> dict:
    with session() as s:
        u = s.get(User, row.expert_id)
    return {"id": row.id, "title": row.title, "summary": row.summary, "status": row.status, "created_at": row.created_at,
            "expert": {"id": row.expert_id, "name": u.name if u else row.expert_id}, "thumb": row.thumb, "duration": row.duration,
            "steps_count": row.steps_count, "verification_status": row.verification_status, "listed": bool(row.listing_id),
            "listing_id": row.listing_id, "source_kind": row.source_kind, "test": row.test}


@app.get("/api/skills")
async def skills_list(status: str | None = None, expert_id: str | None = None, include_test: bool = False):
    with session() as s:
        rows = s.exec(select(SkillRow)).all()
    out = [summary(r) for r in rows if (not status or r.status == status) and (not expert_id or r.expert_id == expert_id)
           and (include_test or not r.test)]
    return sorted(out, key=lambda r: r["created_at"], reverse=True)


@app.post("/api/skills")
async def skills_create(request: Request, x_tt_robotics_user: str | None = Header(default=None)):
    uid = user_id(x_tt_robotics_user)
    ctype = request.headers.get("content-type", "")
    with session() as s:
        u = s.get(User, uid if (s.get(User, uid) and s.get(User, uid).role == "expert") else "u_maria")
    expert = {"id": u.id, "name": u.name, "title": u.title}
    if ctype.startswith("multipart/"):
        form = await request.form()
        f = form.get("file")
        if f is None:
            raise HTTPException(400, "file is required")
        sid = new_id("sk")
        ext = Path(getattr(f, "filename", "") or "upload.mp4").suffix or ".mp4"
        if ext.lower() not in (".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"):
            raise HTTPException(400, "upload a video file (mp4, mov, webm, mkv, avi)")
        raw = await save_upload(f, skill_dir(sid) / f"upload{ext}", MAX_VIDEO_BYTES)
        skill = _new_skill(sid, _expert(form.get("expert"), expert), {"kind": "upload", "raw_path": str(raw)}, form.get("title"),
                           _truthy(form.get("consent")))
        return {"skill_id": sid, "status": skill["status"]}
    body = await request.json()
    if body.get("source") == "sample":
        sample = next((x for x in seed.samples() if x["id"] == body.get("sample_id")), None)
        if not sample:
            raise HTTPException(404, "no such sample")
        skill = seed.create_skill_from_sample(sample, expert_id=expert["id"], title=body.get("title"))
        return {"skill_id": skill["id"], "status": skill["status"]}
    if body.get("source") == "live":
        sid = new_id("sk")
        skill = _new_skill(sid, _expert(body.get("expert"), expert), {"kind": "live"}, body.get("title"), _truthy(body.get("consent")))
        return {"skill_id": sid, "status": skill["status"]}
    raise HTTPException(400, "source must be sample, live, or a multipart upload")


def _truthy(v) -> bool:
    return str(v).strip().lower() in ("1", "true", "yes", "on") if v is not None and not isinstance(v, bool) else bool(v)


def _expert(name, fallback: dict) -> dict:
    """The expert named at capture (free text, CONTRACT 2b); the old persona header otherwise."""
    if isinstance(name, dict):
        name = name.get("name")
    return people.ensure_person(name, "expert") if name and str(name).strip() else fallback


def _new_skill(sid: str, expert: dict, source: dict, title: str | None, consented: bool = False) -> dict:
    from .db import now
    title = title if title and str(title).strip() else None
    skill = {"id": sid, "title": title or "New skill", "title_hint": title, "summary": "", "status": "draft", "created_at": now(),
             "title_locked": bool(title),   # a title given at the start is kept as typed (the CLI's PATCH does the same)
             "test": bool(title and title.startswith("QA ")),
             "expert": expert, "source": source, "steps": [], "qa": [], "verification": {"status": "pending"}, "robot": {},
             "consent": people.consent(consented, False, expert["name"] if consented else None, now() if consented else None)}
    return save_skill(skill, create=True)


@app.get("/api/skills/{skill_id}")
async def skills_get(skill_id: str):
    sk = load_skill(skill_id)
    if not sk:
        return err(404, "not_found", f"no skill {skill_id}")
    sk = dict(sk)
    sk.pop("title_hint", None)
    src = dict(sk.get("source") or {})
    src.pop("raw_path", None)
    sk["source"] = src
    sk["listing_id"] = sk.get("listing_id")
    sk["written_without"] = sk.get("written_without") or []   # DECISIONS 40: ["llm"] when the steps are drafts
    sk["consent"] = people.view(sk.get("consent"))
    job = jobs.active_for(skill_id, "process")
    sk["job_id"] = job.id if job else None
    return sk


@app.patch("/api/skills/{skill_id}")
async def skills_patch(skill_id: str, body: dict):
    sk = load_skill(skill_id)
    if not sk:
        return err(404, "not_found", f"no skill {skill_id}")
    for k in ("title", "summary"):
        if k in body:
            sk[k] = body[k]
    if body.get("expert"):
        try:
            sk["expert"] = _expert(body["expert"], sk.get("expert") or {})
        except ValueError as e:
            return err(400, "bad_request", str(e))
    if isinstance(body.get("consent"), dict):
        sk["consent"] = people.update(sk.get("consent"), body["consent"], (sk.get("expert") or {}).get("name"))
    if body.get("title"):
        sk["title_locked"] = True  # the writer will not rename it
    if str(body.get("title", "")).startswith("QA "):
        sk["test"] = True
    if "steps" in body:
        by_id = {s["id"]: s for s in body["steps"] if "id" in s}
        for st in sk.get("steps", []):
            upd = by_id.get(st["id"], {})
            for k in ("title", "instruction", "why", "tips"):
                if k in upd:
                    st[k] = upd[k]
                    if k == "why":
                        st["why_source"] = "expert"
    if "qa" in body:
        for upd in body["qa"]:
            for q in sk.get("qa", []):
                if q.get("question") == upd.get("question") or (upd.get("step_index") and q.get("step_index") == upd.get("step_index")):
                    q["answer"] = upd.get("answer")
                    q["pending"] = False
                    st = next((s for s in sk.get("steps", []) if s["index"] == q.get("step_index")), None)
                    if st and upd.get("answer"):
                        st["why"], st["why_source"] = upd["answer"], "expert"
    out = save_skill(sk)
    return {**out, "consent": people.view(out.get("consent"))}


@app.delete("/api/skills/{skill_id}")
async def skills_delete(skill_id: str):
    if any(jobs.active_for(skill_id, k) for k in ("process", "verify", "train", "evaluate", "audit")):
        return err(409, "busy", "a job is running on this skill; delete it when the job ends")
    removed = market.delete_listings_of(skill_id)
    delete_skill(skill_id)
    return {"ok": True, "listings_removed": removed}


@app.get("/api/skills/{skill_id}/tracks")
async def skills_tracks(skill_id: str):
    p = tracks_path(skill_id)
    if not p.exists():
        return err(404, "not_found", "no tracks yet")
    return FileResponse(p, media_type="application/json")


@app.get("/api/skills/{skill_id}/twin")
async def skills_twin(skill_id: str):
    p = twin_path(skill_id)
    if not p.exists():
        return err(404, "not_found", "no twin yet")
    return FileResponse(p, media_type="application/json")


@app.get("/api/skills/{skill_id}/pointcloud")
async def skills_pointcloud(skill_id: str):
    p = pointcloud_path(skill_id)
    if not p.exists():
        return err(404, "not_found", "no point cloud yet")
    data = p.read_bytes()
    return Response(content=data, media_type="application/octet-stream", headers={"X-Points": str(len(data) // 24)})


@app.post("/api/skills/{skill_id}/process")
async def skills_process(skill_id: str):
    if not load_skill(skill_id):
        return err(404, "not_found", f"no skill {skill_id}")
    running = jobs.active_for(skill_id, "process")
    if running:
        return {"job_id": running.id, "command": running.cli}
    job = start_job(skill_id)
    return {"job_id": job.id, "command": job.cli}


@app.post("/api/skills/{skill_id}/run")
async def skills_run(skill_id: str, request: Request):
    """Run the skill's remaining steps as one job (DECISIONS 29): `{preset: quick|realistic, from: step|null}`."""
    try:
        body = await request.json() if await request.body() else {}
    except ValueError:
        return err(400, "bad_request", "the body must be JSON: {preset, from}")
    body = body if isinstance(body, dict) else {}
    try:
        job = runall.start(skill_id, body.get("preset"), body.get("from"))
    except runall.RunError as e:
        return err(e.status, e.code, str(e), e.detail)
    return {"job_id": job.id, "command": job.cli}


@app.post("/api/skills/{skill_id}/verify")
async def skills_verify(skill_id: str):
    from .pipeline import geometry
    from .pipeline.process import source_video
    sk = load_skill(skill_id)
    if not sk:
        return err(404, "not_found", f"no skill {skill_id}")

    async def go(job: jobs.Job):
        from .db import now
        job.start_stage("verify", models=[model_label("vggt")])
        src = source_video(skill_id)
        dur = (sk.get("source") or {}).get("duration") or 10.0
        times = geometry.pick_times(dur, 4)
        frames = (read_json(tracks_path(skill_id)) or {}).get("frames", [])
        res, imgs, _ = await geometry.reconstruct(src, times)
        m = geometry.consistency(res, frames, times)
        s2 = load_skill(skill_id)
        s2["verification"] = {"status": geometry.verdict(m["score"]), "score": m["score"], "method": "VGGT multi-view consistency",
                              "details": m, "checked_at": now(), "pointcloud": f"/api/skills/{skill_id}/pointcloud"}
        save_skill(s2)
        job.finish_stage("verify", detail=f"score {m['score']:.2f}")
        return {"verification": s2["verification"]}

    job = jobs.run(jobs.create("verify", skill_id, ["verify"], cli=commands.skill_verify(skill_id)), go)
    return {"job_id": job.id, "command": job.cli}


@app.post("/api/skills/{skill_id}/audit")
async def skills_audit(skill_id: str, file: UploadFile = File(...), worker: str = Form("Sam Okafor")):
    """Quality and safety: compare a worker's recorded run with the expert's skill."""
    sk = load_skill(skill_id)
    if not sk or sk.get("status") != "ready":
        return err(400, "bad_request", "audits need a ready skill")
    aid = audit.new_audit_id()
    ext = Path(file.filename or "run.mp4").suffix.lower() or ".mp4"
    if ext not in (".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"):
        raise HTTPException(400, "upload a video file (mp4, mov, webm, mkv, avi)")
    raw = await save_upload(file, audit.audits_dir(skill_id) / f"{aid}{ext}", MAX_VIDEO_BYTES)
    job = jobs.run(jobs.create("audit", skill_id, audit.STAGES, cli=commands.audit_run(skill_id, file.filename or raw.name, worker)),
                   lambda j: audit.run_audit(j, skill_id, raw, aid, worker))
    return {"job_id": job.id, "audit_id": aid, "command": job.cli}


@app.get("/api/skills/{skill_id}/audits")
async def skills_audits(skill_id: str):
    return audit.list_audits(skill_id)


@app.get("/api/skills/{skill_id}/audits/{audit_id}")
async def skills_audit_get(skill_id: str, audit_id: str):
    r = read_json(audit.audits_dir(skill_id) / f"{audit_id}.json")
    return r if r else err(404, "not_found", f"no audit {audit_id}")


@app.post("/api/skills/{skill_id}/answer")
async def skills_answer(skill_id: str, file: UploadFile | None = File(default=None), question: str = Form(""),
                        step_index: int | None = Form(default=None), text: str = Form("")):
    """The expert answers a pending why-question by voice (Whisper) or text; the step's why is updated."""
    sk = load_skill(skill_id)
    if not sk:
        return err(404, "not_found", f"no skill {skill_id}")
    served_by = []
    if file is not None:
        text, sb = await speech.stt(await read_upload(file, MAX_AUDIO_BYTES), file.filename or "answer.wav")
        served_by.append(sb)
    if not text:
        raise HTTPException(400, "no answer")
    q = next((x for x in sk.get("qa", []) if (step_index and x.get("step_index") == step_index) or (question and x.get("question") == question)), None)
    if q is None:
        q = {"step_index": step_index, "question": question or "(volunteered)", "t": 0.0}
        sk.setdefault("qa", []).append(q)
    q["answer"], q["pending"] = text, False
    st = next((s for s in sk.get("steps", []) if s["index"] == q.get("step_index")), None)
    if st:
        st["why"], st["why_source"] = text, "expert"
    save_skill(sk)
    return {"text": text, "skill": sk, "served_by": served_by}


# ------------------------------------------------------------------------------------ jobs
@app.get("/api/jobs")
async def jobs_list(kind: str | None = None, skill_id: str | None = None, status: str | None = None, limit: int = 50):
    """Jobs newest first; `kind` and `status` take comma-separated lists."""
    return jobs.list_jobs(kind, skill_id, status, limit)


@app.get("/api/jobs/{job_id}")
async def jobs_get(job_id: str):
    j = jobs.get(job_id)
    if not j:
        return err(404, "not_found", f"no job {job_id}")
    return j


@app.get("/api/jobs/{job_id}/log")
async def jobs_log(job_id: str, after: int = 0, limit: int = 1000):
    got = jobs.read_log(job_id, after, max(1, min(limit, 5000)))
    if got is None:
        return err(404, "not_found", f"no job {job_id}")
    lines, nxt = got
    return {"lines": lines, "next": nxt}


@app.post("/api/jobs/{job_id}/cancel")
async def jobs_cancel(job_id: str):
    snap = jobs.cancel(job_id)
    if snap is not None:
        return snap
    j = jobs.get(job_id)
    if not j:
        return err(404, "not_found", f"no job {job_id}")
    return err(409, "not_running", f"job {job_id} is already {j['status']}", {"job": j})


@app.websocket("/ws/jobs/{job_id}")
async def jobs_ws(ws: WebSocket, job_id: str):
    """Snapshots on every change, plus typed events: `{"type": "log"|"step"|"progress"|"error", ...}`."""
    await ws.accept()
    job = jobs.JOBS.get(job_id)
    if not job:
        snap = jobs.get(job_id)
        await ws.send_json(snap or {"error": "no such job"})
        await ws.close()
        return
    q = job.subscribe()
    try:
        while True:
            msg = await q.get()
            await ws.send_json(msg)
            if "type" not in msg and msg["status"] in jobs.TERMINAL:
                break
    except WebSocketDisconnect:
        pass
    finally:
        job.unsubscribe(q)
        try:
            await ws.close()
        except RuntimeError:
            pass


# ------------------------------------------------------------------------------------ live capture
@app.websocket("/ws/capture/{skill_id}")
async def capture_ws(ws: WebSocket, skill_id: str):
    await capture.run(ws, skill_id)


# ------------------------------------------------------------------------------------ speech
@app.post("/api/speech/tts")
async def tts_(body: dict):
    text = (body.get("text") or "").strip()
    if not text:
        raise HTTPException(400, "text is required")
    path, dur, sb = await speech.tts(text[:600], body.get("voice", "default"))
    return {"audio": media_url(path), "duration": round(dur, 2), "served_by": [sb]}


@app.get("/api/speech/tts/stream")
async def tts_stream_(text: str):
    """Streaming WAV for low-latency playback (`<audio src=...>`)."""
    return StreamingResponse(speech.tts_stream(text[:600]), media_type="audio/wav")


@app.post("/api/speech/stt")
async def stt_(file: UploadFile = File(...)):
    text, sb = await speech.stt(await read_upload(file, MAX_AUDIO_BYTES), file.filename or "speech.wav")
    return {"text": text, "served_by": [sb]}


# ------------------------------------------------------------------------------------ learn
@app.get("/api/learn/lessons")
async def lessons(x_tt_robotics_user: str | None = Header(default=None), include_test: bool = False):
    uid = user_id(x_tt_robotics_user)
    with session() as s:
        rows = [r for r in s.exec(select(SkillRow).where(SkillRow.status == "ready")).all() if include_test or not r.test]
        prog = {p.skill_id: p for p in s.exec(select(LessonProgress).where(LessonProgress.trainee_id == uid)).all()}
    out = []
    for r in rows:
        p = prog.get(r.id)
        out.append({**summary(r), "skill_id": r.id,
                    "progress": {"steps_done": p.steps_done, "steps_total": p.steps_total, "best_score": p.best_score,
                                 "passed": p.passed} if p else None})
    return out


@app.get("/api/learn/lessons/{skill_id}")
async def lesson(skill_id: str, lang: str = "en"):
    sk = load_skill(skill_id)
    if not sk:
        return err(404, "not_found", f"no skill {skill_id}")
    nar = sk.get("narration") or {}
    if lang != "en":
        if lang not in writer.LANGS:
            return err(400, "bad_request", f"unsupported language {lang}; use one of {', '.join(writer.LANGS)}")
        tr = await i18n.translate(skill_id, lang)
        by_i = {s["index"]: s for s in tr.get("steps", [])}
        sk = {**sk, "title": tr.get("title") or sk.get("title"), "summary": tr.get("summary") or sk.get("summary"),
              "quiz": tr.get("quiz") or sk.get("quiz"), "safety": tr.get("safety") or sk.get("safety"),
              "steps": [{**st, **{k: by_i.get(st["index"], {}).get(k) or st.get(k) for k in ("title", "instruction", "why", "tips")}}
                        for st in sk.get("steps", [])]}
        nar = tr.get("narration") or {}
    return {"skill_id": skill_id, "title": sk.get("title"), "summary": sk.get("summary"), "expert": sk.get("expert"),
            "video": (sk.get("source") or {}).get("video"), "intro_audio": (nar.get("intro") or {}).get("audio"),
            "steps": [{**{k: st.get(k) for k in ("id", "index", "title", "instruction", "why", "why_source", "keyframe", "t_start",
                                                  "t_end", "tips", "objects", "hand", "gaze_target")},
                       "narration_audio": (nar.get(st["id"]) or {}).get("audio"), "narration_text": (nar.get(st["id"]) or {}).get("text")}
                      for st in sk.get("steps", [])],
            "quiz": sk.get("quiz", []), "safety": sk.get("safety", []), "lang": lang,
            "languages": [{"code": k, "name": v} for k, v in writer.LANGS.items()]}


@app.post("/api/learn/sessions")
async def learn_session(body: dict, x_tt_robotics_user: str | None = Header(default=None)):
    sid = new_id("ls")
    trainee = people.ensure_person(body["trainee"], "trainee")["id"] if str(body.get("trainee") or "").strip() else \
        (user_id(x_tt_robotics_user) if x_tt_robotics_user else "u_sam")
    practice.SESSIONS[sid] = {"skill_id": body["skill_id"], "trainee_id": trainee, "lang": body.get("lang", "en")}
    return {"session_id": sid, "trainee_id": trainee}


@app.websocket("/ws/learn/{session_id}")
async def learn_ws(ws: WebSocket, session_id: str):
    await practice.run(ws, session_id)


@app.post("/api/learn/sessions/{session_id}/complete")
async def learn_complete(session_id: str, body: dict):
    from .db import now
    meta = practice.SESSIONS.get(session_id)
    if not meta:
        return err(404, "not_found", "unknown session")
    sk = load_skill(meta["skill_id"]) or {}
    quiz = sk.get("quiz", [])
    answers = body.get("quiz_answers", [])
    right = sum(1 for q, a in zip(quiz, answers) if q.get("answer") == a)
    score = right / len(quiz) if quiz else 1.0
    passed = score >= 0.66
    cert = None
    with session() as s:
        row = s.exec(select(LessonProgress).where(LessonProgress.trainee_id == meta["trainee_id"],
                                                  LessonProgress.skill_id == meta["skill_id"])).first()
        row = row or LessonProgress(trainee_id=meta["trainee_id"], skill_id=meta["skill_id"], steps_total=len(sk.get("steps", [])))
        row.quiz_score, row.passed, row.updated_at = round(score, 3), passed or row.passed, now()
        if passed:
            u = s.get(User, meta["trainee_id"])
            cert = _certificate(u.name if u else meta["trainee_id"], sk, score)
            row.certificate = cert
        s.add(row)
        s.commit()
    return {"score": round(score, 3), "passed": passed, "certificate": cert}


def _certificate(name: str, sk: dict, score: float) -> str:
    from .db import now
    d = MEDIA / "certs"
    d.mkdir(parents=True, exist_ok=True)
    slug = new_id("cert")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800">
<rect width="1200" height="800" fill="#07080b"/><rect x="24" y="24" width="1152" height="752" rx="20" fill="none" stroke="#2b3240"/>
<text x="80" y="140" fill="#7cf5d4" font-family="Inter,Arial" font-size="22" letter-spacing="6">TT-ROBOTICS · SKILL CERTIFICATE</text>
<text x="80" y="300" fill="#f2f4f8" font-family="Inter,Arial" font-size="64" font-weight="600">{_x(name)}</text>
<text x="80" y="380" fill="#aab3c2" font-family="Inter,Arial" font-size="30">has learned</text>
<text x="80" y="450" fill="#f2f4f8" font-family="Inter,Arial" font-size="44">{_x(sk.get('title', 'a skill'))}</text>
<text x="80" y="520" fill="#aab3c2" font-family="Inter,Arial" font-size="26">taught by {_x((sk.get('expert') or {}).get('name', 'an expert'))} · quiz {round(score * 100)}%</text>
<text x="80" y="700" fill="#6b7586" font-family="JetBrains Mono,monospace" font-size="20">{now()} · {slug}</text></svg>"""
    p = d / f"{slug}.svg"
    p.write_text(svg)
    return media_url(p)


def _x(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


@app.get("/api/learn/progress")
async def learn_progress():
    with session() as s:
        rows = s.exec(select(LessonProgress)).all()
        out = []
        for p in rows:
            u = s.get(User, p.trainee_id)
            sk = s.get(SkillRow, p.skill_id)
            out.append({"trainee": {"id": p.trainee_id, "name": u.name if u else p.trainee_id, "title": u.title if u else ""},
                        "skill_id": p.skill_id, "skill_title": sk.title if sk else "", "steps_done": p.steps_done,
                        "steps_total": p.steps_total, "best_score": p.best_score, "quiz_score": p.quiz_score, "passed": p.passed,
                        "certificate": p.certificate, "updated_at": p.updated_at})
    return sorted(out, key=lambda r: r["updated_at"], reverse=True)


@app.post("/api/tutor/{skill_id}/ask")
async def tutor_ask(skill_id: str, request: Request):
    sk = load_skill(skill_id)
    if not sk:
        return err(404, "not_found", f"no skill {skill_id}")
    speech.GATE.person_active()   # keep the voice free while the answer is written
    ctype = request.headers.get("content-type", "")
    transcript = None
    if ctype.startswith("multipart/"):
        form = await request.form()
        lang = form.get("lang") or "en"
        f = form.get("audio") or form.get("file")
        question = form.get("question") or ""
        history = json.loads(form.get("history") or "[]")
        if f is not None:
            transcript, _ = await speech.stt(await read_upload(f, MAX_AUDIO_BYTES), getattr(f, "filename", None) or "question.wav")
            question = transcript
    else:
        body = await request.json()
        question, lang, history = body.get("question", ""), body.get("lang", "en"), body.get("history", [])
    if not question.strip():
        raise HTTPException(400, "question is required")
    msgs = writer.tutor_messages(sk, question, lang, history)

    async def events():
        """Text deltas as they stream; each finished sentence is spoken right away (`event: audio`, in order)."""
        if transcript is not None:
            yield f"event: transcript\ndata: {json.dumps({'text': transcript})}\n\n"
        text, pending = "", ""
        voices: list[asyncio.Task] = []
        sent = 0

        def speak(sentence: str) -> None:
            if sentence.strip() and len(voices) < 4:
                voices.append(asyncio.create_task(speech.tts(_speakable(sentence))))

        def ready_audio():
            nonlocal sent
            out = []
            while sent < len(voices) and voices[sent].done():
                t = voices[sent]
                if not t.cancelled() and t.exception() is None:
                    path, dur, _ = t.result()
                    out.append({"index": sent, "audio": media_url(path), "duration": round(dur, 2)})
                sent += 1
            return out

        try:
            async for delta in llm.chat_stream(msgs, max_tokens=400):
                text += delta
                pending += delta
                for cut in _sentence_cuts(pending, clause=not voices):
                    speak(pending[:cut])
                    pending = pending[cut:]
                yield f"event: delta\ndata: {json.dumps({'text': delta})}\n\n"
                for a in ready_audio():
                    yield f"event: audio\ndata: {json.dumps(a)}\n\n"
        except ModelUnavailable as e:
            yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"
            return
        speak(pending)
        sources = [f"st{st['index']}" for st in sk.get("steps", []) if st.get("title") and st["title"].lower()[:12] in text.lower()]
        # The text is final now; the remaining sentences' audio follows, then `end` closes the stream.
        yield f"event: done\ndata: {json.dumps({'text': text.strip(), 'audio_parts': len(voices), 'sources': sources, 'question': question})}\n\n"
        for i in range(sent, len(voices)):
            try:
                await voices[i]
            except ModelUnavailable:
                pass
            for a in ready_audio():
                yield f"event: audio\ndata: {json.dumps(a)}\n\n"
        yield "event: end\ndata: {}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def _sentence_cuts(s: str, clause: bool = False) -> list[int]:
    """Lengths of the complete sentences at the start of a streaming buffer (cut after '. ', '? ', '! ').
    With `clause`, the first piece may end at ', ', '; ' or ': ' once it is 24 characters long, so the
    first audio of an answer comes sooner (S2 Pro takes about twice a sentence's length to speak it)."""
    cuts, last = [], 0
    for i in range(1, len(s)):
        if s[i] != " ":
            continue
        if (s[i - 1] in ".?!" and i - last > 12) or (clause and not cuts and s[i - 1] in ",;:" and i - last >= 24):
            cuts.append(i - last)
            last = i
    return cuts


def _speakable(text: str, max_chars: int = 320) -> str:
    text = text.replace("*", "").replace("#", "").strip()
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    return cut[: max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! ")) + 1] or cut


# ------------------------------------------------------------------------------------ robot lab
@app.get("/api/robot/scene")
async def robot_scene(skill_id: str | None = None):
    return lab.scene(skill_id)


@app.get("/api/robot/{skill_id}")
async def robot_get(skill_id: str):
    sk = load_skill(skill_id)
    if not sk:
        return err(404, "not_found", f"no skill {skill_id}")
    r = sk.get("robot") or {}
    try:
        lab.sim()
        available = True
    except lab.SimUnavailable:
        available = False
    return {"program": lab.program_for(sk), "policy": r.get("policy") or {"status": "untrained"}, "runs": r.get("runs", []),
            "sim_available": available}


@app.post("/api/robot/{skill_id}/train")
async def robot_train(skill_id: str, body: dict | None = None):
    body = body or {}
    lab.sim()
    job = jobs.run(jobs.create("train", skill_id, ["demos", "train"]),
                   lambda j: lab.train(j, skill_id, int(body.get("demos", 200)), int(body.get("epochs", 30))),
                   lane="robot")
    return {"job_id": job.id}


@app.post("/api/robot/{skill_id}/evaluate")
async def robot_evaluate(skill_id: str, body: dict | None = None):
    body = body or {}
    lab.sim()
    job = jobs.run(jobs.create("evaluate", skill_id, ["evaluate"]),
                   lambda j: lab.evaluate(j, skill_id, int(body.get("trials", 20)), int(body.get("seed", 0))),
                   lane="robot")
    return {"job_id": job.id}


@app.post("/api/robot/{skill_id}/run")
async def robot_run(skill_id: str, body: dict):
    try:
        rid = lab.start_run(skill_id, body.get("mode", "scripted"), int(body.get("seed", 0)), bool(body.get("realtime", True)))
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return {"run_id": rid}


@app.websocket("/ws/robot/{run_id}")
async def robot_ws(ws: WebSocket, run_id: str):
    try:
        await lab.stream(ws, run_id)
    except lab.SimUnavailable as e:
        await ws.accept()
        await ws.send_json({"type": "error", "message": str(e)})
        await ws.close()


# ------------------------------------------------------------------------------------ exchange
@app.get("/api/exchange/listings")
async def ex_list(q: str = "", industry: str = "", robot: str = "", verified: bool | None = None, include_test: bool = False):
    return market.list_listings(q, industry, robot, verified, include_test)


@app.get("/api/exchange/listings/{listing_id}")
async def ex_get(listing_id: str):
    d = market.get_listing(listing_id)
    return d if d else err(404, "not_found", f"no listing {listing_id}")


@app.post("/api/exchange/listings")
async def ex_create(body: dict, x_tt_robotics_user: str | None = Header(default=None)):
    return market.create_listing(body["skill_id"], body, user_id(x_tt_robotics_user))


@app.delete("/api/exchange/listings/{listing_id}")
async def ex_delete(listing_id: str):
    """Test cleanup: only a listing of a test ("QA ...") skill can be removed, with its licenses and royalties."""
    return market.delete_listing(listing_id)


@app.post("/api/exchange/listings/{listing_id}/license")
async def ex_license(listing_id: str, body: dict, x_tt_robotics_user: str | None = Header(default=None)):
    return market.license_listing(listing_id, body.get("license_type", "robot_deploy"), x_tt_robotics_user or "u_atlas")


@app.get("/api/exchange/library")
async def ex_library(x_tt_robotics_user: str | None = Header(default=None)):
    return market.library(x_tt_robotics_user or "u_atlas")


@app.get("/api/exchange/licenses/{license_id}/pack.zip")
async def ex_pack(license_id: str):
    data, name = await asyncio.to_thread(market.build_pack, license_id)
    return Response(content=data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/api/earnings")
async def earnings_(x_tt_robotics_user: str | None = Header(default=None)):
    return market.earnings(user_id(x_tt_robotics_user))


# ------------------------------------------------------------------------------------ reflex glove
@app.get("/api/reflex/status")
async def reflex_status():
    return await reflex.Client().status()


@app.get("/api/skills/{skill_id}/fingers")
async def skill_fingers(skill_id: str, step: int | None = None, hand: str | None = None):
    if not load_skill(skill_id):
        return err(404, "not_found", f"no skill {skill_id}")
    return reflex.finger_track(skill_id, step, hand)


@app.get("/api/skills/{skill_id}/reflex.py")
async def skill_reflex_file(skill_id: str, step: int | None = None, speed: float = 1.0):
    sk = load_skill(skill_id)
    if not sk:
        return err(404, "not_found", f"no skill {skill_id}")
    track = reflex.finger_track(skill_id, step)
    steps = reflex.movement_steps(track, speed=speed)
    title = sk.get("title", "TT-Robotics skill") + (f", step {step}" if step else "")
    name = reflex.movement_name(skill_id, step)
    src = reflex.movement_file(title, f"{len(steps)} poses from {(sk.get('expert') or {}).get('name', 'an expert')}'s {track['hand']} hand", steps)
    return Response(content=src, media_type="text/x-python", headers={"Content-Disposition": f'attachment; filename="{name}.py"'})


@app.post("/api/reflex/guide")
async def reflex_guide(body: dict):
    """Teach the expert's finger motion (whole skill or one step) to a Reflex glove and play it."""
    skill_id, step = body["skill_id"], body.get("step_index")
    sk = load_skill(skill_id)
    if not sk:
        return err(404, "not_found", f"no skill {skill_id}")
    track = reflex.finger_track(skill_id, step)
    steps = reflex.movement_steps(track, speed=float(body.get("speed", 1.0)))
    if not steps:
        raise HTTPException(400, "no hand motion recorded for that part of the skill")
    client = reflex.Client(body.get("url"))
    st = await client.status()
    name = reflex.movement_name(skill_id, step)
    if not st["connected"]:
        return {"connected": False, "name": name, "steps": steps, "seconds": round(sum(s["seconds"] for s in steps), 2),
                "message": f"No Reflex backend at {client.url}; the virtual glove plays the same steps."}
    title = sk.get("title", "TT-Robotics skill") + (f", step {step}" if step else "")
    await client.teach(name, title, "taught by TT-Robotics", steps)
    await client.play(name)
    return {"connected": True, "name": name, "steps": steps, "seconds": round(sum(s["seconds"] for s in steps), 2)}


@app.post("/api/reflex/stop")
async def reflex_stop():
    client = reflex.Client()
    if (await client.status())["connected"]:
        await client.stop()
    return {"ok": True}


# ------------------------------------------------------------------------------------ pipeline steps
@app.get("/api/pipeline")
async def pipeline_box():
    """The box-level steps: setup, then one `tt serve` step per model group."""
    return await steps.box_steps()


@app.get("/api/skills/{skill_id}/pipeline")
async def pipeline_skill(skill_id: str):
    """A skill's steps in order: skill, task, dataset, train, eval, export, deploy."""
    out = steps.skill_steps(skill_id)
    return out if out is not None else err(404, "not_found", f"no skill {skill_id}")


@app.post("/api/pipeline/preview")
async def pipeline_preview(body: dict):
    """The command a step would run with edited params: `{skill_id|null, key, params}` → `{command, argv}`."""
    try:
        return steps.preview(body.get("skill_id"), str(body.get("key") or ""), dict(body.get("params") or {}))
    except steps.PreviewError as e:
        return err(e.status, e.code, str(e))


# The robot card's v2 routes (CONTRACT 3), included here once its module exists.
if importlib.util.find_spec("tt_robotics.robot.api") is not None:
    from .robot import api as robot_api

    app.include_router(robot_api.router)

# The robotics group's routes (/api/robotics, v3 CONTRACT 3): core's and every card's router module.
from .robotics import api as robotics_api  # noqa: E402

for _router in robotics_api.routers():
    app.include_router(_router)


# ------------------------------------------------------------------------------------ static
app.mount("/media", StaticFiles(directory=str(MEDIA), check_dir=False), name="media")   # created at startup
_sim_dir = WEB_DIST / "sim" if (WEB_DIST / "sim").exists() else WEB_PUBLIC / "sim"
if _sim_dir.exists():
    app.mount("/sim", StaticFiles(directory=str(_sim_dir)), name="sim")
if (WEB_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIST / "assets")), name="assets")


@app.get("/{path:path}", include_in_schema=False)
async def spa(path: str):
    if path.startswith(("api/", "ws/", "media/")):
        return err(404, "not_found", f"/{path}")
    root = WEB_DIST.resolve()
    f = (WEB_DIST / path).resolve()
    if path and f.is_relative_to(root) and f.is_file():
        return FileResponse(f)
    index = WEB_DIST / "index.html"
    if index.exists():
        return FileResponse(index)
    return JSONResponse({"tt_robotics": VERSION, "web": "not built yet: run npm run build in web/"})


__all__ = ["app", "SAMPLES"]
