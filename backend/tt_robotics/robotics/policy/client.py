# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Talk to one policy server through the contract: a live URL or a directory of recorded responses.

    policy = connect("http://127.0.0.1:21030")         # or connect(recorded="a/recording/dir")
    info = policy.info()                                 # contract.Info (an adapted server's is built for it)
    reply = policy.predict(policy.demo().request.model_dump())

`connect` reads `/info` once: a server that follows the contract gets `PolicyClient`; a server in X-VLA's shape
gets the one documented adapter (`adapter.XVLAClient`, contract "reduced"). Nothing here knows any model.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import contract

#: a predict can take seconds on a busy host (X-VLA: ~5 s per chunk)
PREDICT_TIMEOUT_S = 120.0
READ_TIMEOUT_S = 10.0


class Unreachable(Exception):
    """No answer from the server: refused, reset, closed early or timed out (any httpx transport error)."""


class Starting(Exception):
    """The server answers but is not ready for requests: HTTP 503 (which the contract allows while a server starts),
    or a /health or /info that says `starting`."""


class HttpError(Exception):
    """An endpoint answered with an HTTP error: a failing server, not a document of another shape."""

    def __init__(self, path: str, status: int, doc: Any):
        self.path, self.status, self.doc = path, status, doc
        super().__init__(f"{path}: HTTP {status}" + (f"; got {str(doc)[:300]}" if doc not in (None, "") else ""))


class NoTarget(Exception):
    """No policy named, and none can be looked up here (pass its URL)."""


class NoPolicy(LookupError):
    """Nothing running goes by that name, or no robotics policy runs."""


class Ambiguous(LookupError):
    """Several running policies match; `names` lists them."""

    def __init__(self, names: list[str]):
        self.names = names
        super().__init__("several policies run: " + ", ".join(names))


def target(model: str | None) -> str:
    """MODEL -> the policy's base URL (v3 CONTRACT 1): a URL as is; an instance name from `tt robotics status`, a
    Hub id or a container through the Run stage's `running.resolve`; nothing -> the one robotics policy that runs.
    Raises NoTarget (no Run stage here), NoPolicy, Ambiguous."""
    if model and model.startswith(("http://", "https://")):
        return model.rstrip("/")
    try:
        from .. import running
    except ImportError:                       # the Run stage's library is not in this build
        raise NoTarget("no policy named" if model is None else f"cannot look up {model!r} here") from None
    if model is None:
        rows = [r for r in running.running(probe=False) if r.role == "policy"]
        if not rows:
            raise NoPolicy("no robotics policy is running")
    else:
        try:
            rows = running.resolve(model)
        except running.NotRunning:
            raise NoPolicy(f"nothing running goes by {model!r}") from None
        rows = [r for r in rows if r.role == "policy"] or rows
    if len(rows) > 1:
        raise Ambiguous([r.name for r in rows])
    return rows[0].endpoint.rstrip("/")


def _row_at(url: str, probe: bool):
    """The `tt robotics status` row serving at `url`, else None: also when what runs cannot be read here."""
    try:
        from .. import running
        rows = running.running(probe=probe)
    except Exception:   # noqa: BLE001 - only a better message hangs on it, never the command
        return None
    return next((r for r in rows if r.endpoint.rstrip("/") == url.rstrip("/")), None)


def starting(url: str) -> str | None:
    """The name `tt robotics status` gives the model at `url` while its health is `starting` (its container is up, its
    server does not answer yet), else None: also when nothing runs there or what runs cannot be read here."""
    row = _row_at(url, probe=True)
    return (row.group or row.name) if row is not None and row.health == "starting" else None


def name_at(url: str) -> str | None:
    """The name `tt robotics status` gives the model at `url` (what `logs` and `stop` take), else None."""
    row = _row_at(url, probe=False)
    return (row.group or row.name) if row is not None else None


def bundle_at(url: str) -> str | None:
    """The bundle `tt robotics status` says serves at `url` (a Hub id or a local package), else None."""
    row = _row_at(url, probe=False)
    return (row.bundle or row.model) if row is not None else None


@dataclass
class Reply:
    status: int
    doc: Any                     # the JSON body, or the text when it is not JSON
    ms: float | None = None      # client round trip (None for a recording)

    @property
    def ok(self) -> bool:
        return self.status == 200


RECORDED = {"/health": "health.json", "/info": "info.json", "/demo": "demo.json", "/predict": "predict.json"}


class HttpTransport:
    """A live server. With `record`, every 200 answer of a contract endpoint is also written to `record/<name>.json`
    (a recording `RecordedTransport` and `check --recorded` read back)."""

    def __init__(self, url: str, record: Path | None = None):
        import httpx

        self.url = url.rstrip("/")
        self.record = record
        self._http = httpx.Client(base_url=self.url, timeout=READ_TIMEOUT_S)

    def _call(self, method: str, path: str, body: Any = None, timeout: float = READ_TIMEOUT_S) -> Reply:
        import httpx

        t0 = time.perf_counter()
        try:
            r = self._http.request(method, path, json=body, timeout=timeout)
        except httpx.TransportError as e:   # also a reset (ReadError) from a container whose server is not up yet
            raise Unreachable(f"{self.url}{path}: {type(e).__name__}: {e}") from None
        ms = 1000.0 * (time.perf_counter() - t0)
        try:
            doc = r.json()
        except ValueError:
            doc = r.text
        if self.record is not None and r.status_code == 200 and path in RECORDED:
            self.record.mkdir(parents=True, exist_ok=True)
            (self.record / RECORDED[path]).write_text(json.dumps(doc, indent=None if path == "/demo" else 1) + "\n")
        return Reply(r.status_code, doc, ms)

    def get(self, path: str) -> Reply:
        return self._call("GET", path)

    def post(self, path: str, body: Any) -> Reply:
        return self._call("POST", path, body, timeout=PREDICT_TIMEOUT_S)

    def close(self) -> None:
        self._http.close()


class RecordedTransport:
    """Answers from `DIR/{health,info,demo,predict}.json` (404 for a file that is not there). Device-free."""

    def __init__(self, directory: str | Path):
        self.dir = Path(directory)
        if not (self.dir / "info.json").is_file():
            raise FileNotFoundError(f"{self.dir}: no info.json (a recording holds health/info/demo/predict.json)")
        self.url = f"recorded:{self.dir}"

    def _read(self, path: str) -> Reply:
        f = self.dir / RECORDED.get(path, "-")
        if not f.is_file():
            return Reply(404, {"detail": "Not Found"})
        return Reply(200, json.loads(f.read_text()))

    def get(self, path: str) -> Reply:
        return self._read(path)

    def post(self, path: str, body: Any) -> Reply:
        return self._read(path)

    def close(self) -> None:
        pass


class PolicyClient:
    """A server that follows the contract."""

    contract = "full"

    def __init__(self, transport, raw_info: dict | None = None):
        self.transport = transport
        self.url = transport.url
        self._raw_info = raw_info
        self.notes: list[str] = []

    # ---- the contract's endpoints
    def health(self) -> Reply:
        return self.transport.get("/health")

    def raw_info(self) -> dict:
        if self._raw_info is None:
            r = self.transport.get("/info")
            if r.status == 503:
                raise Starting(f"{self.url}/info: HTTP 503; got {str(r.doc)[:300]}")
            if not r.ok and r.status != 404:   # a failing server; one without /info at all is not on the contract
                raise HttpError("/info", r.status, r.doc)
            if not r.ok:
                raise contract.ContractError("info", [contract.FieldError("/info", f"HTTP {r.status}", got=r.doc)])
            self._raw_info = r.doc
        return self._raw_info

    def info(self) -> contract.Info:
        return contract.parse("info", self.raw_info())

    def demo(self) -> contract.Demo | None:
        """The server's demo request (and expected output), None when it ships none (404). Raises Starting on a 503,
        HttpError on another HTTP error, and ContractError only for a 200 answer of another shape."""
        r = self.transport.get("/demo")
        if r.status == 404:
            return None
        if r.status == 503:
            raise Starting(f"{self.url}/demo: HTTP 503; got {str(r.doc)[:300]}")
        if not r.ok:
            raise HttpError("/demo", r.status, r.doc)
        return contract.parse("demo", r.doc)

    def wire(self, body: dict) -> dict:
        """The body as it goes over the wire (an adapter translates it)."""
        return body

    def answer(self, doc: Any) -> Any:
        """A 200 /predict body in the contract's shape (an adapter translates it)."""
        return doc

    def predict(self, body: dict) -> Reply:
        r = self.transport.post("/predict", self.wire(body))
        return Reply(r.status, self.answer(r.doc) if r.ok else r.doc, r.ms)

    def reset(self) -> bool | None:
        """True when the server reset, None when it has no /reset (it is optional)."""
        r = self.transport.post("/reset", {})
        if r.status in (404, 405):
            return None
        return r.ok

    def close(self) -> None:
        self.transport.close()


def connect(url: str | None = None, recorded: str | Path | None = None, record: Path | None = None):
    """The client for a live server (`url`, its answers saved to `record` if given) or a recording (`recorded`):
    PolicyClient, or the adapter's client when `/info` is in X-VLA's shape. Raises Unreachable, Starting (a 503
    from `/info`), HttpError (another HTTP error), or ContractError when there is no `/info` or it is of another
    shape."""
    from .adapter import adapt

    transport = RecordedTransport(recorded) if recorded is not None else HttpTransport(url or "", record)
    client = PolicyClient(transport)
    return adapt(client)
