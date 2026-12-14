# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The reference app's pipeline verbs (`tt-robotics demo …`): `skill`, `jobs`, `cancel`, `audit`, `lesson`, `open`.

HTTP clients of the running app (`client.app_url()`). Progress and failure cards go to stderr; a
command's result goes to stdout (with `--json`, only the JSON). The robot verbs live in cli/robot.py; a job's
log (`job_log`) is the top-level `logs` (cli/run.py), which every job shares.
"""
from __future__ import annotations

from pathlib import Path

import typer

from . import client
from .client import call, demo, follow, run_verb, start, tt
from .common import emit_json
from .ui import Failure, Ui

VIDEO_TYPES = (".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v")
PANEL_SKILLS, PANEL_JOBS = "Skills and lessons", "Jobs"


def _size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n} B"


def _video(path: Path) -> Path:
    if not path.is_file():
        raise Failure(f"No video at {path}", consequence="Nothing was uploaded.")
    if path.suffix.lower() not in VIDEO_TYPES:
        raise Failure(f"{path.name} is not a video TT-Robotics reads", detail=f"Use one of {', '.join(VIDEO_TYPES)}.",
                      consequence="Nothing was uploaded.")
    return path


def _table(rows: list[list[str]], header: list[str]) -> str:
    widths = [max(len(str(r[i])) for r in [header, *rows]) for i in range(len(header))]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    return "\n".join(fmt.format(*[str(c) for c in r]).rstrip() for r in [header, *rows])


def _upload(video: Path, ui: Ui, *, title: str | None = None, expert: str | None = None, consent: bool = False) -> str:
    """Upload a video as a new skill (with its expert and consent); returns the skill id."""
    v = _video(video)
    ui.say(f"Uploading {v.name} ({_size(v.stat().st_size)}) to {client.app_url()}")
    form = {k: x for k, x in {"title": title, "expert": expert, "consent": "1" if consent else None}.items() if x}
    with v.open("rb") as fh:
        made = call("POST", "/api/skills", files={"file": (v.name, fh, "video/mp4")}, data=form, timeout=900.0)
    sid = made["skill_id"]
    if title:   # a title given here is the skill's name, not a placeholder the writer may replace
        call("PATCH", f"/api/skills/{sid}", json={"title": title})
    return sid


def _skill_ready(skill_id: str, ui: Ui, hint: bool = True) -> dict:
    sk = call("GET", f"/api/skills/{skill_id}")
    ver = sk.get("verification") or {}
    score = f" · {ver['score']:.2f}" if isinstance(ver.get("score"), (int, float)) else ""
    ui.say(f"Skill {skill_id} is {sk.get('status')}: {client.app_url()}/skills/{skill_id}", "success" if sk.get("status") == "ready" else None)
    ui.note(f"“{sk.get('title')}” · {len(sk.get('steps') or [])} steps · 3D check {ver.get('status', 'pending')}{score}")
    if sk.get("status") == "ready" and hint:   # the short form (v3 D41); `task init` … `eval` stay for step by step
        ui.say(f"Next: {demo(f'run {skill_id} --preset quick')}")
        ui.note("the task check, a dataset, training and evaluation in one job: minutes on the CPU "
                "(--preset realistic: 10-15 minutes)")
    return sk


def register(app: typer.Typer) -> None:
    skill_app = typer.Typer(help="Turn a video of an expert into a skill; list, show and process skills.", no_args_is_help=True)
    app.add_typer(skill_app, name="skill", rich_help_panel=PANEL_SKILLS)

    def skill_ingest(
        video: Path = typer.Argument(..., help="The video of the expert doing the task."),
        title: str = typer.Option(None, "--title", help="The skill's name (kept; without it the writer names the skill)."),
        expert: str = typer.Option(None, "--expert", help="The expert in the video (a name)."),
        consent: bool = typer.Option(False, "--consent", help="The expert agrees to their motion data being used (needed to export it)."),
        detach: bool = typer.Option(False, "--detach", help="Start processing and return; follow it with `logs`."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Upload a video and turn it into a skill: hands, gaze and parts, the steps and the why, a 3D check."""
        ui = Ui()

        def go():
            sid = _upload(video, ui, title=title, expert=expert, consent=consent)
            ui.say(f"Processing {sid}")
            res, snap = start(f"/api/skills/{sid}/process", ui, detach=detach)
            out = {"ok": True, "skill_id": sid, "job_id": res["job_id"], "command": res.get("command")}
            if snap is not None:
                out["skill"] = _skill_ready(sid, ui)
                out["job"] = snap
            if json_out:
                emit_json(out)
        run_verb(go, json_out)
    skill_app.command("ingest")(skill_ingest)
    app.command("ingest", rich_help_panel=PANEL_SKILLS)(skill_ingest)   # the short form: `demo ingest VIDEO` (v3 D41)

    @skill_app.command("list")
    def skill_list(json_out: bool = typer.Option(False, "--json", help="Print the skills as JSON on stdout.")) -> None:
        """The skills in this TT-Robotics, newest first."""
        def go():
            items = call("GET", "/api/skills")
            if json_out:
                emit_json(items)
                return
            if not items:
                typer.echo(f"No skills yet. Make one: {demo('ingest VIDEO')}")
                return
            typer.echo(_table([[s["id"], s["status"], s["title"], s.get("steps_count", 0), s.get("verification_status", ""),
                                s.get("created_at", "")] for s in items], ["SKILL", "STATUS", "TITLE", "STEPS", "3D CHECK", "CREATED"]))
        run_verb(go, json_out)

    @skill_app.command("show")
    def skill_show(skill: str, json_out: bool = typer.Option(False, "--json", help="Print the skill as JSON on stdout.")) -> None:
        """One skill: its steps, why, 3D check and where to open it."""
        def go():
            sk = call("GET", f"/api/skills/{skill}")
            if json_out:
                emit_json(sk)
                return
            ver = sk.get("verification") or {}
            exp = sk.get("expert")
            typer.echo(f"{sk['id']}  {sk.get('title')}  ({sk.get('status')})")
            typer.echo(f"expert     {exp.get('name') if isinstance(exp, dict) else exp or '-'}")
            c = sk.get("consent") or {}
            typer.echo("consent    " + (f"motion data yes (by {c.get('by') or '?'}, {c.get('at') or '?'})" if c.get("motion_data")
                                         else f"motion data not given; exports need it: {demo(f'skill consent {sk['id']}')}"))
            typer.echo(f"3D check   {ver.get('status', 'pending')}" + (f" {ver['score']:.2f}" if isinstance(ver.get("score"), (int, float)) else ""))
            typer.echo(f"open       {client.app_url()}/skills/{sk['id']}")
            for st in sk.get("steps") or []:
                typer.echo(f"  {st.get('index', '?'):>2}. {st.get('title', '')}")
                if st.get("why"):
                    typer.echo(f"      why: {st['why']}")
        run_verb(go, json_out)

    @skill_app.command("consent")
    def skill_consent(
        skill: str,
        by: str = typer.Option(None, "--by", help="Who gives it (default: the skill's expert)."),
        revoke: bool = typer.Option(False, "--revoke", help="Withdraw consent instead."),
        json_out: bool = typer.Option(False, "--json", help="Print the consent as JSON on stdout."),
    ) -> None:
        """Record the expert's consent to use their motion data (exports need it), or withdraw it."""
        ui = Ui()

        def go():
            body = {"consent": {"motion_data": not revoke, **({"by": by} if by else {})}}
            sk = call("PATCH", f"/api/skills/{skill}", json=body)
            c = sk.get("consent") or {}
            if json_out:
                emit_json(c)
            ui.say(f"{skill}: motion data consent " + (f"given by {c.get('by')} at {c.get('at')}" if c.get("motion_data") else "withdrawn"))
        run_verb(go, json_out)

    @skill_app.command("process")
    def skill_process(
        skill: str,
        detach: bool = typer.Option(False, "--detach", help="Start and return; follow it with `logs`."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Process a skill's video again (every stage)."""
        ui = Ui()

        def go():
            res, snap = start(f"/api/skills/{skill}/process", ui, detach=detach)
            sk = _skill_ready(skill, ui) if snap is not None else None
            if json_out:
                emit_json({"ok": True, **res, "job": snap, "skill": sk})
        run_verb(go, json_out)

    @skill_app.command("verify")
    def skill_verify(
        skill: str,
        detach: bool = typer.Option(False, "--detach", help="Start and return; follow it with `logs`."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Run the 3D check (VGGT-1B) on a skill's video alone."""
        ui = Ui()

        def go():
            res, snap = start(f"/api/skills/{skill}/verify", ui, detach=detach)
            if snap is not None:
                ver = (snap.get("result") or {}).get("verification") or {}
                ui.say(f"3D check: {ver.get('status')}" + (f" · {ver['score']:.2f}" if isinstance(ver.get("score"), (int, float)) else ""))
            if json_out:
                emit_json({"ok": True, **res, "job": snap})
        run_verb(go, json_out)

    # ------------------------------------------------------------------------------------- run
    @app.command("run", rich_help_panel=PANEL_SKILLS)
    def run_(
        target: str = typer.Argument(..., help="A video to make a skill from, or an existing skill id."),
        preset: str = typer.Option("realistic", "--preset", help="realistic (1,000 episodes, 20k steps x 3 seeds) or quick."),
        from_: str = typer.Option(None, "--from", help="Start at this step (skill, task, dataset, train, eval); "
                                                       "later steps use the newest results of the earlier ones."),
        title: str = typer.Option(None, "--title", help="For a video: the skill's name."),
        expert: str = typer.Option(None, "--expert", help="For a video: the expert in it."),
        consent: bool = typer.Option(False, "--consent", help="For a video: the expert agrees to their motion data being used."),
        detach: bool = typer.Option(False, "--detach", help="Start the run and return; follow it with `logs`."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Run every stage: the skill (from a video), the task check, a dataset, training and evaluation.

        One job in the app (the web UI's "Run remaining steps" is the same job); this follows its log."""
        ui = Ui()
        run_verb(lambda: _run(target, preset, ui, from_key=from_, title=title, expert=expert, consent=consent, detach=detach,
                              json_out=json_out), json_out)

    # ------------------------------------------------------------------------------------ jobs
    @app.command("jobs", rich_help_panel=PANEL_JOBS)
    def jobs_(
        kind: str = typer.Option(None, "--kind", help="Only these kinds (comma-separated)."),
        skill: str = typer.Option(None, "--skill", help="Only this skill's jobs."),
        status: str = typer.Option(None, "--status", help="Only these statuses (comma-separated)."),
        limit: int = typer.Option(20, "--limit", help="At most this many."),
        json_out: bool = typer.Option(False, "--json", help="Print the jobs as JSON on stdout."),
    ) -> None:
        """TT-Robotics' jobs, newest first: the same jobs the web UI's step panels show."""
        def go():
            params = {k: v for k, v in {"kind": kind, "skill_id": skill, "status": status, "limit": limit}.items() if v is not None}
            items = call("GET", "/api/jobs", params=params)
            if json_out:
                emit_json(items)
                return
            if not items:
                typer.echo("No jobs.")
                return
            typer.echo(_table([[j["id"], j["kind"], j["status"], f"{round(100 * (j.get('progress') or 0))}%", j.get("skill_id") or "-",
                                j.get("cli") or ""] for j in items], ["JOB", "KIND", "STATUS", "DONE", "SKILL", "COMMAND"]))
        run_verb(go, json_out)

    @app.command("cancel", rich_help_panel=PANEL_JOBS)
    def cancel_(job: str, json_out: bool = typer.Option(False, "--json", help="Print the job as JSON on stdout.")) -> None:
        """Stop a running job (it ends as cancelled; work in progress is dropped)."""
        ui = Ui()

        def go():
            snap = call("POST", f"/api/jobs/{job}/cancel")
            if json_out:
                emit_json(snap)
            ui.say(f"Job {job} is {snap['status']}" + (f" ({snap['cli']})" if snap.get("cli") else ""))
        run_verb(go, json_out)

    # ----------------------------------------------------------------------------------- audit
    audit_app = typer.Typer(help="Compare a worker's recorded run with the expert's skill.", no_args_is_help=True)
    app.add_typer(audit_app, name="audit", rich_help_panel=PANEL_SKILLS)

    @audit_app.command("run")
    def audit_run(
        skill: str,
        video: Path = typer.Argument(..., help="The worker's recorded run."),
        worker: str = typer.Option(None, "--worker", help="The worker's name."),
        detach: bool = typer.Option(False, "--detach", help="Start and return; follow it with `logs`."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Check a worker's run against the skill: missing and out-of-order steps, where they looked."""
        ui = Ui()

        def go():
            v = _video(video)
            ui.say(f"Uploading {v.name} ({_size(v.stat().st_size)})")
            with v.open("rb") as fh:
                res, snap = start(f"/api/skills/{skill}/audit", ui, detach=detach, files={"file": (v.name, fh, "video/mp4")},
                                  data={"worker": worker} if worker else {}, timeout=900.0)
            report = call("GET", f"/api/skills/{skill}/audits/{res['audit_id']}") if snap is not None else None
            if report:
                summ = report.get("summary") or {}
                ui.say(f"Audit {res['audit_id']}: {summ.get('done', '?')} of {summ.get('steps_total', '?')} steps done, "
                       f"{summ.get('out_of_order', 0)} out of order, {summ.get('missing', 0)} missing")
            if json_out:
                emit_json({"ok": True, **res, "job": snap, "report": report})
        run_verb(go, json_out)

    @audit_app.command("show")
    def audit_show(skill: str, audit: str = typer.Argument(None, help="One audit (default: list them)."),
                   json_out: bool = typer.Option(False, "--json", help="Print as JSON on stdout.")) -> None:
        """The audits of a skill, or one audit's report."""
        def go():
            data = call("GET", f"/api/skills/{skill}/audits" + (f"/{audit}" if audit else ""))
            if json_out:
                emit_json(data)
                return
            if audit:
                for st in data.get("steps") or []:
                    typer.echo(f"  {st.get('index'):>2}. {st.get('status', ''):<12} {st.get('title', '')}")
                return
            typer.echo(_table([[a["id"], a.get("worker", ""), a.get("created_at", ""), (a.get("summary") or {}).get("score", "")]
                               for a in data], ["AUDIT", "WORKER", "CREATED", "SCORE"]) if data else "No audits yet.")
        run_verb(go, json_out)

    # ---------------------------------------------------------------------------------- lesson
    lesson_app = typer.Typer(help="Lessons made from skills: list them, show one (in another language).", no_args_is_help=True)
    app.add_typer(lesson_app, name="lesson", rich_help_panel=PANEL_SKILLS)

    @lesson_app.command("list")
    def lesson_list(json_out: bool = typer.Option(False, "--json", help="Print as JSON on stdout.")) -> None:
        """The lessons (every ready skill is one)."""
        def go():
            items = call("GET", "/api/learn/lessons")
            if json_out:
                emit_json(items)
                return
            typer.echo(_table([[x["skill_id"], x.get("title", ""), x.get("steps_count", 0)] for x in items],
                              ["SKILL", "LESSON", "STEPS"]) if items else "No lessons yet: a ready skill is a lesson.")
        run_verb(go, json_out)

    @lesson_app.command("show")
    def lesson_show(skill: str, lang: str = typer.Option("en", "--lang", help="Language (en, es, fr, de, zh, ja, ko, pt, hi)."),
                    json_out: bool = typer.Option(False, "--json", help="Print as JSON on stdout.")) -> None:
        """A lesson's steps and quiz, translated by gpt-oss-20b when --lang is not en."""
        def go():
            ls = call("GET", f"/api/learn/lessons/{skill}", params={"lang": lang}, timeout=300.0)
            if json_out:
                emit_json(ls)
                return
            typer.echo(f"{ls.get('title')}  ({ls.get('lang')})")
            for st in ls.get("steps") or []:
                typer.echo(f"  {st.get('index'):>2}. {st.get('title', '')}: {st.get('instruction', '')}")
            if ls.get("quiz"):
                typer.echo(f"quiz: {len(ls['quiz'])} questions")
        run_verb(go, json_out)

    # ------------------------------------------------------------------------------------ open
    @app.command("open", rich_help_panel="The app and its models")
    def open_(browser: bool = typer.Option(False, "--browser", help="Also try to open a browser on this machine.")) -> None:
        """Print the web app's address (and open it with --browser)."""
        def go():
            url = client.app_url()
            h = call("GET", "/api/health")
            typer.echo(url)
            if h.get("home"):
                Ui().note(f"TT-Robotics {h.get('version')} · home {h['home']}")
            if url.startswith(("http://127.0.0.1", "http://localhost")):
                port = url.rsplit(":", 1)[1]
                Ui().note(f"From another machine: ssh -L {port}:127.0.0.1:{port} <this box>, then open {url}")
            if browser:
                import webbrowser
                webbrowser.open(url)
        run_verb(go)


def job_log(job: str, *, follow_: bool = False, after: int = 0, json_out: bool = False) -> None:
    """A job's log (its stages, progress and what the models said) on stdout, so `> job.log` keeps it.
    `tt-robotics logs JOB` (cli/run.py) calls this for every job, the reference app's and the robotics commands'."""
    from rich.console import Console

    from .ui import THEME
    ui, out = Ui(), Ui(Console(theme=THEME, highlight=False, soft_wrap=True))   # the log is the result: stdout

    def go():
        if follow_ and not json_out:
            snap = follow(job, out)
            ui.say(f"Job {job} {snap['status']}.", "success")
            return
        page = call("GET", f"/api/jobs/{job}/log", params={"after": after, "limit": 5000})
        if json_out:
            emit_json(page)
            return
        for line in page["lines"]:
            client.print_line(out, line)
    run_verb(go, json_out)


def _start_run(skill_id: str, preset: str, from_key: str | None) -> dict:
    """POST /api/skills/{id}/run; a run already going or a missing input is a card that says what to do."""
    res = call("POST", f"/api/skills/{skill_id}/run", json={"preset": preset, "from": from_key}, ok=(409,))
    e = res.get("error") if isinstance(res, dict) else None
    if not e:
        return res
    d = e.get("detail") or {}
    if e.get("code") == "busy":
        jid = d.get("job_id")
        raise Failure(e.get("message", "A run is already going"), consequence="No second run was started.",
                      actions=[f"Follow it: {tt(f'logs {jid} --follow')}", f"Stop it: {demo(f'cancel {jid}')}"])
    raise Failure(e.get("message", "The run cannot start"), consequence="Nothing was started.",
                  actions=[f"First: {d['next_step']}"] if d.get("next_step") else [])


def _run(target: str, preset: str, ui: Ui, *, from_key=None, title=None, expert=None, consent=False, detach=False,
         json_out=False) -> dict:
    """`tt-robotics run`: start the app's run job (DECISIONS 29) and follow its log, which carries every step's."""
    path = Path(target)
    if path.suffix.lower() in VIDEO_TYPES or path.is_file():
        sid = _upload(path, ui, title=title, expert=expert, consent=consent)
    else:
        sid = target
    res = _start_run(sid, preset, from_key)
    jid = res["job_id"]
    out: dict = {"ok": True, "skill_id": sid, "preset": preset, "job_id": jid, "command": res.get("command")}
    ui.say(f"Run {jid}: {res.get('command')}", "accent")
    if detach:
        ui.say(f"→ Follow it: {tt(f'logs {jid} --follow')}")
        if json_out:
            emit_json(out)
        return out
    snap = follow(jid, ui)
    result = snap.get("result") or {}
    out.update({k: result.get(k) for k in ("jobs", "task_check", "dataset_id", "run_id", "eval_id")})
    ui.say("")
    out["skill"] = _skill_ready(sid, ui, hint=False)   # `run` went on to the task itself
    ev = out["eval"] = call("GET", f"/api/v2/robot/evals/{result['eval_id']}") if result.get("eval_id") else None
    try:
        from .robot import eval_table
        table = eval_table(ev) if ev else ""
    except (ImportError, KeyError, TypeError):
        table = "\n".join(f"{s_['name']}: {s_.get('k')}/{s_.get('n')}" for s_ in (ev or {}).get("splits") or [])
    if json_out:
        emit_json(out)
    elif table:
        typer.echo(table)
    return out   # the run's log ended with its next steps (export, deploy)
