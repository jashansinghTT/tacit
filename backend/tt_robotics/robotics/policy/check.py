# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`tt robotics check` (DEVSTACK-683): send one observation through the contract and say whether the answer is right.

    result = run(connect("http://127.0.0.1:21030"))                     # the server's /demo request
    result = run(client, observation=json.load(open("obs.json")))       # your own; checked against /info first

Checks, in order: `/health`; `/info` follows the contract; the request (the server's `/demo` one, or yours) fits
`/info` field by field; `/predict` answers 200; the answer follows the contract and has every action group at the
advertised width and horizon, with finite values; and, when `/demo` ships an expected output, the answer correlates
with it (Pearson over all actions, the demo's own gate or 0.999). A refusal from the server is reported against the
fields its message names. A server that says it is still starting (`starting`, or HTTP 503, which the contract allows
while it starts) is not checked: the result says so (`starting`).
"""
from __future__ import annotations

import json
import math
import shlex
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from . import contract
from .client import HttpError, Starting, Unreachable
from .contract import FieldError

NON_FINITE = "non-finite values"
WRONG_HORIZON = "wrong horizon"     # an answer in the contract's shape that disagrees with /info: a model bug
STARTING = "the server is still starting"


@dataclass
class CheckResult:
    ok: bool
    url: str
    model: str | None = None
    contract: str = "full"                     # "full", or "reduced" through the adapter
    request: str = "demo"                      # "demo" or "observation"
    sent: bool = False
    shape_ok: bool | None = None
    finite: bool | None = None
    matches_expected: bool | None = None       # None: nothing to compare with
    pcc: float | None = None
    pcc_min: float | None = None
    max_abs_err: float | None = None
    horizon: int | None = None
    actions: dict[str, list[int]] = field(default_factory=dict)      # group -> [rows, width] received
    errors: list[dict] = field(default_factory=list)
    timing_ms: dict[str, float | None] = field(default_factory=lambda: {"client": None, "server": None, "device": None})
    curl: str | None = None
    payload: str | None = None
    payload_format: str = "contract"          # "server": an adapted server's own wire format (not for --observation)
    # what of the server does not follow the contract: "/info", "/demo" (a 200 of another shape), "/predict" (it
    # refuses the contract's request fields), "/predict answer" (an answer the contract's schema rejects)
    off_contract: list[str] = field(default_factory=list)
    starting: bool = False                    # the server answers but is not ready yet: nothing was checked
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _pcc(a: list[float], b: list[float]) -> float:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    da = [x - ma for x in a]
    db = [y - mb for y in b]
    num = sum(x * y for x, y in zip(da, db))
    den = math.sqrt(sum(x * x for x in da) * sum(y * y for y in db))
    if den == 0:
        return 1.0 if a == b else 0.0
    return num / den


def compare(got: dict, expected: dict, order: list[str]) -> tuple[float, float]:
    """(Pearson correlation, largest absolute difference) of two chunks over the groups in `order`."""
    a, b = [], []
    for g in order:
        ga, gb = contract.action_rows(got[g]), contract.action_rows(expected[g])
        if ga is None or gb is None or len(ga) != len(gb):
            raise ValueError(f"group {g}: shapes differ")
        for ra, rb in zip(ga, gb):
            if len(ra) != len(rb):
                raise ValueError(f"group {g}: widths differ")
            a += ra
            b += rb
    return _pcc(a, b), max((abs(x - y) for x, y in zip(a, b)), default=0.0)


def check_answer(doc: Any, inputs: contract.Inputs) -> tuple[list[FieldError], dict[str, list[int]], bool]:
    """Problems of a /predict answer against `inputs`: (errors, shapes received, every value finite)."""
    errors = [FieldError(f"response.{e.field}", e.problem, e.expected, e.got)
              for e in contract.validate("predict-response", doc)]
    if errors:
        return errors, {}, False
    H = inputs.action_horizon
    shapes: dict[str, list[int]] = {}
    finite = True
    if doc["action_horizon"] != H:
        errors.append(FieldError("response.action_horizon", WRONG_HORIZON, expected=H, got=doc["action_horizon"]))
    for g, width in inputs.action_groups.items():
        if g not in doc["actions"]:
            errors.append(FieldError(f"actions.{g}", "missing action group", expected=f"{H} x {width}"))
            continue
        r = contract.action_rows(doc["actions"][g])
        if r is None:
            errors.append(FieldError(f"actions.{g}", "not rows of numbers", expected=f"{H} x {width}"))
            continue
        widths = sorted({len(x) for x in r})
        shapes[g] = [len(r), widths[0] if len(widths) == 1 else -1]
        if len(r) != H or widths != [width]:
            got = f"{len(r)} x {widths[0]}" if len(widths) == 1 else f"{len(r)} rows of widths {widths}"
            errors.append(FieldError(f"actions.{g}", "wrong shape", expected=f"{H} x {width}", got=got))
        if any(not math.isfinite(x) for row in r for x in row):
            finite = False
            errors.append(FieldError(f"actions.{g}", NON_FINITE, expected="finite numbers"))
    for g in doc["actions"]:
        if g not in inputs.action_groups:
            errors.append(FieldError(f"actions.{g}", "unexpected action group", expected=list(inputs.action_groups)))
    return errors, shapes, finite


CONTRACT_REQUEST_FIELDS = tuple(contract.PredictRequest.model_fields)


def request_schema_refusal(status: int, detail: Any) -> str | None:
    """When a server refuses a request that fits its /info because its own request schema has other field names
    (HTTP 422 naming the contract's `images`, `state` or `instruction` as missing or not allowed): what it wants and
    refuses, in words. None for any other refusal."""
    if status != 422 or not isinstance(detail, list):
        return None
    missing, refused = [], []
    for d in detail:
        loc = d.get("loc") if isinstance(d, dict) else None
        if not isinstance(loc, list) or len(loc) != 2 or loc[0] != "body" or not isinstance(loc[1], str):
            continue
        if d.get("type") == "missing":
            missing.append(loc[1])
        elif d.get("type") == "extra_forbidden":
            refused.append(loc[1])
    if not set(missing + refused) & set(CONTRACT_REQUEST_FIELDS):
        return None
    return "; ".join(x for x in (f"it wants {', '.join(missing)}" if missing else "",
                                 f"it refuses {', '.join(refused)}" if refused else "") if x)


def curl_for(url: str, payload: Path) -> str:
    return (f"curl -sS -X POST {shlex.quote(url + '/predict')} -H 'Content-Type: application/json' "
            f"--data-binary @{shlex.quote(str(payload))}")


def payload_path(url: str, directory: Path | None = None) -> Path:
    from ...config import DATA

    host = url.split("://", 1)[-1].replace(":", "-").replace("/", "")
    return (directory or DATA / "policy") / f"predict-{host}.json"


def run(client, observation: dict | None = None, payload_dir: Path | None = None) -> CheckResult:
    """One check of the policy behind `client` (from `connect`). Never raises for a server problem: the result
    says what failed, by field."""
    res = CheckResult(ok=False, url=client.url, contract=client.contract,
                      request="observation" if observation is not None else "demo")
    res.notes = list(client.notes)
    err = res.errors.append

    # 1. health and info
    try:
        h = client.health()
    except Unreachable as e:
        err(FieldError("/health", "no answer", got=str(e)).to_dict())
        return res
    if h.status == 503 or (isinstance(h.doc, dict) and h.doc.get("status") == "starting"):
        err(FieldError("/health", STARTING, expected="status ok").to_dict())
        res.starting = True
        return res
    for e in contract.validate("health", h.doc):
        err(FieldError(f"health.{e.field}", e.problem, e.expected, e.got).to_dict())
    try:
        info = client.info()
    except contract.ContractError as e:
        res.errors += [FieldError(f"info.{x.field}", x.problem, x.expected, x.got).to_dict() for x in e.errors]
        res.off_contract.append("/info")
        return res
    except Starting as e:
        err(FieldError("/info", STARTING, got=str(e)).to_dict())
        res.starting = True
        return res
    inputs = info.inputs
    res.model = info.name or info.model
    res.horizon = inputs.action_horizon
    if info.status == "starting":
        err(FieldError("info.status", STARTING, expected="ok", got="starting").to_dict())
        res.starting = True
        return res

    # 2. the request
    demo = None
    if observation is None:
        try:
            demo = client.demo()
        except Starting as e:
            err(FieldError("/demo", STARTING, got=str(e)).to_dict())
            res.starting = True
            return res
        except HttpError as e:        # a failing server, not a document of another shape
            err(FieldError("/demo", f"HTTP {e.status}", got=e.doc).to_dict())
            return res
        except contract.ContractError as e:
            res.errors += [FieldError(f"demo.{x.field}", x.problem, x.expected, x.got).to_dict() for x in e.errors]
            res.off_contract.append("/demo")
            return res
        if demo is None:
            err(FieldError("/demo", "the server ships no demo request",
                           expected="GET /demo, or pass your own observation (--observation FILE)").to_dict())
            return res
        body = demo.request.model_dump()
    else:
        body = observation
    problems = contract.validate_observation(body, inputs)
    if problems:
        where = "demo.request" if demo is not None else "observation"
        res.errors += [FieldError(p.field, p.problem, p.expected, p.got).to_dict() for p in problems]
        res.notes.append(f"the {where} does not fit /info; nothing was sent")
        return res

    # 3. send it (and leave a curl that sends the same bytes)
    if not client.url.startswith("recorded:"):
        path = payload_path(client.url, payload_dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(client.wire(body)))
        res.payload = str(path)
        res.payload_format = "contract" if client.contract == "full" else "server"
        res.curl = curl_for(client.url, path)
    try:
        reply = client.predict(body)
    except Unreachable as e:
        err(FieldError("/predict", "no answer", got=str(e)).to_dict())
        return res
    res.sent = True
    res.timing_ms["client"] = None if reply.ms is None else round(reply.ms, 2)
    if reply.status == 503:
        err(FieldError("/predict", STARTING, got=str(reply.doc)[:300]).to_dict())
        res.starting = True
        return res
    if not reply.ok:
        detail = reply.doc.get("detail", reply.doc) if isinstance(reply.doc, dict) else reply.doc
        wants = request_schema_refusal(reply.status, detail)
        if wants:
            err(FieldError("/predict", f"takes its own request format, not the contract's (HTTP {reply.status}): {wants}"
                           ).to_dict())
            res.off_contract.append("/predict")
            return res
        named = contract.fields_in(detail, inputs) or ["/predict"]
        text = detail if isinstance(detail, str) else json.dumps(detail)
        for i, f in enumerate(named):   # the server's words once, not once per field they name
            err(FieldError(f, f"refused by the server (HTTP {reply.status})", got=None if i else text[:300]).to_dict())
        return res

    # 4. the answer
    problems, res.actions, res.finite = check_answer(reply.doc, inputs)
    res.errors += [p.to_dict() for p in problems]
    if any(p.field.startswith("response.") and p.problem != WRONG_HORIZON for p in problems):
        res.off_contract.append("/predict answer")    # the schema rejects it; a horizon /info disagrees with is a bug
    res.shape_ok = all(p.problem == NON_FINITE for p in problems)
    if isinstance(reply.doc, dict) and isinstance(reply.doc.get("timing_ms"), dict):
        t = reply.doc["timing_ms"]
        res.timing_ms["server"] = t.get("total")
        res.timing_ms["device"] = t.get("device")

    # 5. against the expected output, when the demo ships one
    if demo is not None and demo.expected is not None and res.shape_ok and res.finite:
        order = [g for g in inputs.action_groups if g in demo.expected.actions]
        try:
            res.pcc, res.max_abs_err = compare(reply.doc["actions"], demo.expected.actions, order)
        except ValueError as e:
            err(FieldError("demo.expected.actions", "cannot be compared", got=str(e)).to_dict())
        else:
            gates = demo.expected.gates
            res.pcc_min = (gates.smoke_pcc_min_actions if gates and gates.smoke_pcc_min_actions is not None
                           else contract.DEFAULT_PCC_MIN)
            res.pcc, res.max_abs_err = round(res.pcc, 6), round(res.max_abs_err, 6)
            res.matches_expected = res.pcc >= res.pcc_min
            if not res.matches_expected:
                err(FieldError("actions", "does not match the demo's expected output",
                               expected=f"PCC >= {res.pcc_min}", got=f"PCC {res.pcc}").to_dict())
    res.ok = not res.errors
    return res
