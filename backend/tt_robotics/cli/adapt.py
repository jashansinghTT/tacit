# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The Adapt stage (DEVSTACK-686): `dataset validate`, `dataset convert`, `finetune`.

`dataset validate PATH` reads a LeRobot dataset or a ROS 2 bag and checks it, field by field, against a policy's spec:
the policy served here (`--model`, found as `spec` finds it) or a spec on disk (`--spec`). The table goes to stdout
(with `--json`, one document); a mismatch ends in a failure card on stderr naming each field, and exits 1. Exit codes:
0 the dataset fits, 1 it does not (or the policy cannot be read), 2 usage, 7 a dataset kind this build does not read.
`dataset convert SRC DST --to lerobot|lerobot-v21|mcap` writes a ROS 2 bag as a LeRobot dataset or the reverse, with
the simulator's writers, and checks what it wrote. `finetune MODEL --dataset PATH` is the fine-tuning job (dataset in,
checkpoint out, the chips it takes); no framework fine-tunes these policies on Tenstorrent hardware yet, so it exits 7
saying why, what a job would need and what to do meanwhile (`finetune --list` for every model family).
"""
from __future__ import annotations

from pathlib import Path
from typing import NoReturn

import typer

from .common import emit_json, prog
from .ui import Failure, Ui, tilde

PANEL = "Adapt"
MODEL_HELP = ("The served policy to check against: its URL or a name from `tt robotics status`. "
              "Default: the one that runs.")
SPEC_HELP = ("A policy's spec on disk instead of a served policy: a recording directory "
             "(`tt robotics check MODEL --record DIR`), its /info as JSON, or `tt robotics spec --json` output.")
MAP_HELP = ("Pair a policy field with a dataset key whose name differs: FIELD=KEY, or FIELD=KEY[START:END] for part of "
            "a vector. FIELD is images.CAMERA, state.GROUP or actions.GROUP; KEY a LeRobot feature or a ROS topic. "
            "Repeat it or separate pairs with commas.")


def _fail(f: Failure, json_out: bool, doc: dict | None = None) -> NoReturn:
    Ui().card(f)
    if json_out:
        emit_json({**(doc or {"ok": False}), "error": f.to_dict()})
    raise typer.Exit(f.code)


def _read_failure(e: Exception, path: Path) -> Failure:
    """The card for a dataset that cannot be read (read.Unsupported: exit 7, read.NotADataset: exit 2)."""
    from ..robotics.data import read as rd

    if isinstance(e, rd.Unsupported):
        return Failure(str(e), actions=[f"Convert it first: {e.next_step}"], code=7)
    why = str(e)
    for shown in (f"{path}: ", f"{path.expanduser()}: "):
        why = why.removeprefix(shown)
    return Failure(f"{tilde(path)} is not a dataset TT-Robotics can read", detail=why[:1].upper() + why[1:], code=2,
                   actions=["A LeRobot dataset has meta/info.json; a ROS 2 bag is .mcap or a rosbag2 directory "
                            "(metadata.yaml)"])


def _maps(items: list[str] | None) -> list[str]:
    return [x for item in items or [] for x in item.split(",") if x.strip()]


def _command(path: Path, model: str | None, spec: Path | None, maps: list[str]) -> str:
    from .. import commands
    cmd = commands.render_robotics("dataset validate", str(path), model=model, spec=spec, map=maps or None)["command"]
    return cmd if prog() == "tt robotics" else cmd.replace("tt robotics", prog(), 1)


def _policy_info(model: str | None, spec: Path | None):
    """(info, policy, notes) from a spec on disk or the served policy, or a Failure card."""
    from ..robotics.data import validate as v
    from ..robotics.policy.contract import ContractError

    if spec is not None:
        try:
            return v.load_spec(spec)
        except v.SpecError as e:
            raise Failure("Not a policy spec", detail=str(e), code=2,
                          actions=["tt robotics check MODEL --record DIR (a recording of a served policy)",
                                   "tt robotics spec MODEL --json > spec.json"]) from None
        except ContractError as e:
            raise Failure(f"{tilde(spec)} does not follow the policy-server contract",
                          detail="; ".join(map(str, e.errors[:6])),
                          actions=["See docs/POLICY-SERVER.md for what /info must say"]) from None
    from .policy import _connect
    c = _connect(model)
    try:
        info = c.info()
    except ContractError as e:
        raise Failure(f"{c.url} does not follow the policy-server contract", detail="; ".join(map(str, e.errors[:6])),
                      actions=["See docs/POLICY-SERVER.md for what /info must say"]) from None
    if info.status == "starting":
        raise Failure(f"{c.url} is still starting", detail="Its /info will be complete once it is ready.",
                      actions=["tt robotics status"])
    policy = {"model": info.model, "name": info.name or info.model, "url": c.url, "contract": c.contract}
    return info, policy, []                    # the policy's own notes are about it, not the dataset


def _print_report(r) -> None:
    from rich.console import Console
    from rich.table import Table
    from rich.text import Text

    con = Console(highlight=False)
    d, p = r.dataset, r.policy
    con.print(Text.assemble(("Dataset  ", "bold"), tilde(d["path"])))
    con.print(Text(f"         {d['summary']}; names from {d['layout']}", style="dim"))
    con.print(Text.assemble(("Policy   ", "bold"), p.get("name") or p.get("model") or "?",
                            (f"  {p['url']}" if p.get("url") else "", "dim"),
                            (f"  (contract {p['contract']})" if p.get("contract") == "reduced" else "", "dim")))
    if p.get("takes"):
        con.print(Text(f"         takes {p['takes']}", style="dim"))
    problems = {}
    for e in r.errors:
        problems.setdefault(e.field, e.problem)
    t = Table(box=None, pad_edge=False, show_edge=False, header_style="bold", padding=(0, 1))
    for head in ("", "FIELD", "DATASET HAS"):
        t.add_column(head)
    for row in r.fields:
        found = Text(row.found)
        if row.paired in ("only one", "--map"):
            found.append(f"  ({row.paired})", style="dim")
        if not row.ok:
            found.append(f"  {problems.get(row.field, 'does not fit')}", style="red")
        t.add_row(Text("✓", style="green") if row.ok else Text("✗", style="bold red"), row.field, found)
    con.print()
    con.print(t)
    if r.unused:
        con.print(Text(f"Not used: {', '.join(r.unused)}", style="dim"))
    for e in (e for e in r.errors if e.field == "dataset"):
        con.print(Text(f"✗ dataset: {e.problem}", style="red"))
    if r.ok:
        con.print(Text(f"✓ The dataset fits {p.get('name') or p.get('model')}: every camera, state group, action "
                       "group and the instruction.", style="green"))


def _mismatch_card(r, path: Path, model: str | None, spec: Path | None, maps: list[str]) -> Failure:
    name = r.policy.get("name") or r.policy.get("model") or "the policy"
    n = len({e.field for e in r.errors if e.field != "dataset"})
    layout = sum(1 for e in r.errors if e.field == "dataset")
    lines = [str(e) for e in r.errors]
    missing = next((e.field for e in r.errors if e.problem.startswith("missing") and e.field != "instruction"), None)
    actions = []
    if r.suggest:
        again = _command(path, model, spec, [*maps, *r.suggest])
        actions.append(f"Pair the fields named differently (check the pairs): {again}")
    elif missing:
        again = _command(path, model, spec, [*maps, f"{missing}=KEY"])
        actions.append(f"A field named differently in the dataset: {again}")
    if spec is None:
        actions.append(f"What the policy takes: {prog()} spec {model or ''}".rstrip())
    elif Path(spec).is_dir():
        actions.append(f"What the policy takes: {prog()} spec --recorded {spec}")
    parts = [f"{n} field{'s' if n != 1 else ''} of the dataset do{'es' if n == 1 else ''} not fit {name}"] if n else []
    if layout:
        parts.append(f"{'the dataset' if n else 'The dataset'} has {layout} layout problem{'s' if layout != 1 else ''}")
    return Failure(", and ".join(parts), detail="\n".join(lines), actions=actions)


def register(app: typer.Typer) -> None:
    dataset_app = typer.Typer(help="Robot datasets (LeRobot, ROS 2 bags): check one against a policy's spec, "
                                   "convert it.",
                              no_args_is_help=True)
    app.add_typer(dataset_app, name="dataset", rich_help_panel=PANEL)

    @dataset_app.command("validate")
    def validate(
        path: Path = typer.Argument(..., exists=True, show_default=False,
                                    help="A LeRobot dataset (its directory) or a ROS 2 bag (.mcap file, rosbag2 "
                                         "directory, or a directory of episodes)."),
        model: str = typer.Option(None, "--model", "-m", help=MODEL_HELP, show_default=False),
        spec: Path = typer.Option(None, "--spec", exists=True, help=SPEC_HELP, show_default=False),
        map_: list[str] = typer.Option(None, "--map", help=MAP_HELP, show_default=False),
        json_out: bool = typer.Option(False, "--json", help="Print the report as JSON on stdout."),
    ) -> None:
        """Check a dataset against a policy's spec, every mismatch named by field.

        Cameras, frame sizes, frames per camera, state and action groups and widths, frame rate, instruction.
        Each mismatch says what the policy expects and what the dataset has."""
        from ..robotics.data import read as rd
        from ..robotics.data import validate as v

        maps = _maps(map_)
        try:
            if spec is not None and model:
                raise Failure("Give --model or --spec, not both",
                              detail="--model is a served policy; --spec a policy's spec on disk.", code=2)
            try:
                ds = rd.read(path)
            except (rd.Unsupported, rd.NotADataset) as e:
                raise _read_failure(e, path) from None
            info, policy, notes = _policy_info(model, spec)
            try:
                report = v.validate(ds, info, policy, v.parse_maps(maps), notes=notes)
            except v.MapError as e:
                raise Failure("--map names nothing", detail=str(e), code=2) from None
        except Failure as f:
            _fail(f, json_out)
        doc = {**report.to_dict(), "command": _command(path, model, spec, maps)}
        if not json_out:
            _print_report(report)
        for note in report.notes:
            Ui().note(note)
        if not report.ok:
            _fail(_mismatch_card(report, path, model, spec, maps), json_out, doc)
        if json_out:
            emit_json(doc)

    @dataset_app.command("convert")
    def convert(
        src: Path = typer.Argument(..., exists=True, show_default=False,
                                   help="The dataset to convert: a ROS 2 bag, or a LeRobot dataset."),
        dst: Path = typer.Argument(None, show_default=False,
                                   help="Where to write it: a new directory (default: next to SRC, named SRC-FORMAT)."),
        to: str = typer.Option(..., "--to", show_default=False,
                               help="lerobot (LeRobot v3.0), lerobot-v21 (v2.1, the layout GR00T reads) or mcap "
                                    "(ROS 2 MCAP, one file per episode)."),
        map_: list[str] = typer.Option(None, "--map", show_default=False,
                                       help="Name or slice a field on the way: FIELD=KEY or FIELD=KEY[START:END], "
                                            "FIELD being images.CAMERA, state.GROUP or actions.GROUP (as in "
                                            "validate). Repeat it or separate pairs with commas."),
        task: str = typer.Option(None, "--task", help="The instruction of every episode, when the source has none "
                                                      "(a ROS bag without a task topic).", show_default=False),
        fps: float = typer.Option(None, "--fps", min=0.1, help="Frames per second of a LeRobot dataset written from "
                                                               "a bag (default: the rate of its first state topic).",
                                  show_default=False),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Convert a dataset between LeRobot and ROS 2 MCAP, then check what was written.

        Cameras, state and action groups and the instruction carry over.
        A bag's topics are sampled at its first state topic's messages."""
        from .. import commands
        from ..robotics.data import convert as cv
        from ..robotics.data import read as rd
        from ..robotics.data import validate as v

        maps = _maps(map_)
        ui = Ui()
        dst = dst or cv.default_dst(src, to)
        try:
            try:
                with ui.step(f"Converting {tilde(src)} to {to}") as st:
                    r = cv.convert(src, dst, to, v.parse_maps(maps), task=task, fps=fps, ui=ui)
                    st.detail = f"{r.episodes} episode{'s' if r.episodes != 1 else ''}, {r.frames:,} frames"
            except (rd.Unsupported, rd.NotADataset) as e:
                raise _read_failure(e, src) from None
            except v.MapError as e:
                raise Failure("--map names nothing", detail=str(e), code=2) from None
            except cv.ConvertError as e:
                raise Failure("Cannot convert", detail=str(e)) from None
        except Failure as f:
            _fail(f, json_out)
        nxt = commands.render_robotics("dataset validate", str(dst))["command"].replace("tt robotics", prog(), 1)
        doc = {**r.to_dict(), "command": commands.render_robotics("dataset convert", str(src), str(dst), to=to,
                                                                  map=maps or None, task=task, fps=fps)["command"],
               "next": f"{nxt} --model MODEL"}
        for note in r.notes:
            ui.note(note)
        if not r.ok:
            _fail(Failure(f"{tilde(dst)} was written but does not read back cleanly", detail="\n".join(r.problems[:12]),
                          actions=[f"{nxt} --model MODEL"]), json_out, doc)
        if json_out:
            emit_json(doc)
            return
        from rich.console import Console
        from rich.text import Text
        con = Console(highlight=False, soft_wrap=True)
        con.print(Text.assemble(("✓ ", "green"), f"{tilde(dst)}  ", (r.dst["summary"], "dim")))
        for k, out in r.names.items():
            con.print(Text(f"  {k} → {out}", style="dim"))
        con.print(f"Next: {nxt} --model MODEL")

    @app.command("finetune", rich_help_panel=PANEL)
    def finetune(
        model: str = typer.Argument(None, show_default=False,
                                    help="The policy to fine-tune: its Hub id (changh95/GR00T-N1.6-3B-p150) or a name "
                                         "from `tt robotics status`."),
        dataset: Path = typer.Option(None, "--dataset", "-d", show_default=False,
                                     help="Your dataset: LeRobot or a ROS 2 bag (check it first with dataset "
                                          "validate)."),
        chips: str = typer.Option(None, "--chips", help="Chips to use, e.g. 2,3 (default: free chips).",
                                  show_default=False),
        steps: int = typer.Option(None, "--steps", min=1, help="Optimizer steps.", show_default=False),
        job_file: Path = typer.Option(None, "--job", show_default=False,
                                      help='Run a job file ({"kind": "finetune", "inputs": {"model": …, "dataset": …, '
                                           '"config": {…}}, "target": "local"}); options override it.'),
        list_families: bool = typer.Option(False, "--list", help="What can be fine-tuned here, what a job needs, and "
                                                                 "what to do meanwhile; then exit."),
        json_out: bool = typer.Option(False, "--json", help="Print the result as JSON on stdout."),
    ) -> None:
        """Fine-tune a robot policy on your dataset: dataset in, checkpoint out, on free chips.

        No framework fine-tunes these policies on Tenstorrent hardware yet.
        The command says so, what a job would need and what to do meanwhile (exit 7)."""
        from ..robotics.data import finetune as ft

        if list_families:
            rows = ft.backends()
            if json_out:
                emit_json({"families": rows, "why_not": ft.FRAMEWORK})
                return
            from rich.console import Console
            from rich.text import Text
            con = Console(highlight=False, soft_wrap=True)
            for r in rows:
                con.print(Text.assemble((r["name"], "bold"), "  ", ("available", "green") if r["available"] else
                                        ("not available here yet", "yellow")))
                con.print(Text(f"  {', '.join(r['models'])}", style="dim"))
                con.print(f"  Needs: {r['needs']}")
                if r["meanwhile"]:
                    con.print(f"  Meanwhile: {r['meanwhile']}")
            if not all(r["available"] for r in rows):
                con.print(Text(f"\nWhy not yet: {ft.FRAMEWORK}", style="dim"))
            return
        job: dict = {}
        try:
            job = ft.read_job(job_file) if job_file else ft.job_from_options(None, None)
            inputs = job.setdefault("inputs", {}) if isinstance(job, dict) else {}
            if model:
                inputs["model"] = model
            if dataset:
                inputs["dataset"] = str(dataset)
            cfg = inputs.setdefault("config", {})
            cfg.update({k: v for k, v in (("chips", chips), ("steps", steps)) if v is not None})
            p = ft.plan(job)
            ui = Ui()
            ui.row("✓", f"Dataset  {p.dataset_summary}", "success")
            with ui.step(f"Fine-tuning {p.model} with {p.backend.name} on chip{'s' if len(p.chips) > 1 else ''} "
                         f"{', '.join(map(str, p.chips))}"):
                rec = ft.run(p, ui)
        except Failure as f:
            fam = ft.family(str((job.get("inputs") or {}).get("model") or "")) if isinstance(job, dict) else None
            _fail(f, json_out, {"ok": False, "job": job, "family": fam.to_dict() if fam else None})
        if json_out:
            emit_json({"ok": rec.state == "done", **rec.to_dict()})
        else:
            Ui().say(f"Checkpoint: {rec.checkpoint}" if rec.checkpoint else f"Fine-tuning {rec.state}.")
