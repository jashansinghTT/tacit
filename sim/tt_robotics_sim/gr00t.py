# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Served policies driving the sim through the policy-server contract (docs/POLICY-SERVER.md).

`ContractController(env, inputs, predict, cameras)` is one closed loop for any policy server on the contract; the
contract's `inputs` say everything it needs, so a new policy needs no code here:

- images: the cameras the server names (a name with "wrist" in it is the wrist camera, any other the exterior one),
  rendered at the scene's camera size, `frames_per_camera` frames each, `video_delta_indices` dataset steps apart
  (oldest first; at `fps`);
- state: each state group from the scene by name (`STATE_GROUPS`: joint_position, gripper_position and eef_9d in
  DROID's conventions, obs = the privileged features the Robot Lab's own policies read). A group the scene cannot give
  is refused before anything runs (`Unsupported`);
- actions: absolute joint targets (`joint_position`, with `gripper_position`) or moves relative to the hand at the
  time of the query (`tcp_delta`, `yaw_delta`, `gripper`), one action per dataset step at `fps`, interpolated to the
  30 Hz control rate.

It queries every `requery` actions. Asynchronous mode never waits: the arm keeps executing the current chunk while the
next query is in flight, and the new chunk takes over at the step whose observation it answered. A failed query is
retried (`retries`); with no fresh action the arm holds the last target, and after `max_misses` failed queries in a
row the loop raises `PolicyServerLost`. `calls` keeps one record per query (client and server times).

`Gr00tController` is that loop for GR00T N1.7's DROID layout (`DROID_INPUTS`), as the Robot Lab's gr00t mode uses it:
the exterior and wrist cameras at 320x180 with the frame from one second earlier (t-15 at 15 Hz), DROID's state, the
current task's instruction, a 40-step chunk of absolute joint targets. The sim is off GR00T's training distribution
(a Panda hand, not a Robotiq; rendered images), so success is not expected: it is the baseline.
"""

from __future__ import annotations

import base64
import os
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import httpx
import numpy as np

from .droid import DROID_HOME, eef_9d, gripper_position
from .env import SimEnv
from .render import Cameras, encode_jpeg
from .scene import CONTROL_HZ

DEFAULT_URL = os.environ.get("TT_ROBOTICS_GR00T_URL", "http://127.0.0.1:21030")
GR00T_HZ = 15
HISTORY_STEPS = 15          # the model's second frame is t-15 at 15 Hz (one second back)
WIDTH, HEIGHT = 320, 180
CAMERAS = {"exterior_image_1_left": "exterior", "wrist_image_left": "wrist"}

#: GR00T N1.7's inputs as its /info gives them (DROID: two cameras, two frames one second apart, three state groups).
DROID_INPUTS = {
    "cameras": list(CAMERAS), "frames_per_camera": 2, "video_delta_indices": [-HISTORY_STEPS, 0], "fps": GR00T_HZ,
    "canonical_image_hw": [HEIGHT, WIDTH], "state_groups": {"eef_9d": 9, "gripper_position": 1, "joint_position": 7},
    "state_steps": 1, "instruction_token_budget": 51,
    "action_groups": {"eef_9d": 9, "gripper_position": 1, "joint_position": 7}, "action_horizon": 40,
}


class Gr00tError(RuntimeError):
    pass


class Unsupported(ValueError):
    """The server asks for something the scene cannot give, or answers with actions it cannot apply."""


class PolicyServerLost(RuntimeError):
    """The policy server stopped answering for longer than the controller tolerates."""


# ------------------------------------------------------------------------------------------------- the scene's side
def _obs_dim() -> int:
    from .features import OBS_DIM
    return OBS_DIM


#: state group -> its width, as the scene supplies it.
STATE_GROUPS = {"joint_position": 7, "gripper_position": 1, "eef_9d": 9, "obs": _obs_dim()}
JOINT_ACTIONS = {"joint_position": 7}              # + gripper_position (1), optional
TCP_ACTIONS = {"tcp_delta": 3, "yaw_delta": 1, "gripper": 1}


def scene_state(env: SimEnv, group: str) -> list[float]:
    """One state group read from the scene."""
    if group == "joint_position":
        return [float(v) for v in env.arm_qpos()]
    if group == "gripper_position":
        return [gripper_position(env.finger_width())]
    if group == "eef_9d":
        m, d = env.model, env.data
        return [float(v) for v in eef_9d(d.xpos[m.body("panda_hand").id], d.xmat[m.body("panda_link7").id].reshape(3, 3))]
    if group == "obs":
        from .features import observe
        return [float(v) for v in observe(env)]
    raise Unsupported(f"the scene has no state group {group!r}")


def droid_state(env: SimEnv) -> dict:
    return {g: scene_state(env, g) for g in ("eef_9d", "gripper_position", "joint_position")}


def problems(inputs: dict) -> list[str]:
    """What in a server's `inputs` the scene cannot do; empty when the loop can run."""
    out = []
    have = ", ".join(f"{g} ({w})" for g, w in STATE_GROUPS.items())
    for g, w in (inputs.get("state_groups") or {}).items():
        if STATE_GROUPS.get(g) != w:
            out.append(f"state group {g!r} of width {w}: the scene supplies {have}")
    if int(inputs.get("state_steps") or 1) != 1:
        out.append(f"state_steps {inputs['state_steps']}: the scene sends one row per state group")
    acts = inputs.get("action_groups") or {}
    joints = all(acts.get(g) == w for g, w in JOINT_ACTIONS.items())
    tcp = all(acts.get(g) == w for g, w in TCP_ACTIONS.items())
    if not (joints or tcp):
        out.append(f"action groups {dict(acts)}: the scene applies joint_position (7) [+ gripper_position (1)] or "
                   "tcp_delta (3) + yaw_delta (1) + gripper (1)")
    n, deltas = int(inputs.get("frames_per_camera") or 1), inputs.get("video_delta_indices")
    if deltas is not None and len(deltas) != n:
        out.append(f"video_delta_indices {deltas} for {n} frames per camera")
    return out


def truncate_instruction(text: str, max_words: int = 30) -> str:
    """GR00T refuses instructions over 51 tokens; 30 words stays well under that."""
    words = text.split()
    return " ".join(words[:max_words])


def _rows(values, horizon: int) -> np.ndarray:
    """An action group of a reply as [horizon, width] (a width-1 group may come as a flat list)."""
    a = np.asarray(values, dtype=float)
    return a.reshape(len(a), -1) if a.ndim <= 2 else a.reshape(horizon, -1)


# ------------------------------------------------------------------------------------------------------ the loop
class ContractController:
    """Steps a SimEnv under a policy server on the contract. Call `step()` once per control step."""

    def __init__(self, env: SimEnv, inputs: dict, predict: Callable[[dict], dict], cameras: Cameras | None = None,
                 requery: int | None = None, instruction_fn: Callable[[], str] | None = None, asynchronous: bool = False,
                 extra_body: dict | None = None, retries: int = 1, max_misses: int = 5, jpeg_quality: int = 95):
        bad = problems(inputs)
        if bad:
            raise Unsupported("; ".join(bad))
        self.env, self.inputs, self.predict = env, inputs, predict
        self.cameras = cameras
        self.cams = list(inputs.get("cameras") or [])
        if self.cams and cameras is None:
            raise Unsupported(f"the server needs cameras {self.cams} and no renderer was given")
        self.scene_cam = {c: "wrist" if "wrist" in c.lower() else "exterior" for c in self.cams}
        self.horizon = int(inputs["action_horizon"])
        self.hz = float(inputs.get("fps") or CONTROL_HZ)
        self.spa = max(1, round(CONTROL_HZ / self.hz))                   # control steps per action
        n = int(inputs.get("frames_per_camera") or 1)
        deltas = inputs.get("video_delta_indices") or list(range(1 - n, 1))
        self.lags = sorted({-int(d) * self.spa for d in deltas}, reverse=True)   # control steps back, oldest first
        self.requery = max(1, int(requery or min(8, max(1, self.horizon // 2))))  # actions between queries
        self.period = self.requery * self.spa
        self.joints = "joint_position" in (inputs.get("action_groups") or {})
        budget = inputs.get("instruction_token_budget")
        self.max_words = int(budget * 0.6) if budget else None              # 51 tokens -> 30 words, as before
        self.max_chars = inputs.get("max_instruction_chars")
        self.instruction_fn = instruction_fn
        self.extra_body = dict(extra_body or {})
        self.retries, self.max_misses, self.jpeg_quality = retries, max_misses, jpeg_quality
        self.frames: dict[int, dict[str, np.ndarray]] = {}
        self.actions: dict[str, np.ndarray] | None = None
        self.pose: tuple[np.ndarray, float] | None = None    # the hand at the query (tcp mode)
        self.query_step = 0
        self.calls: list[dict] = []          # per query: step, applied_at, ms (round trip), server_ms, device_ms
        self.last_query: dict | None = None
        self.misses = 0                      # failed queries in a row
        self.failures = 0                    # failed queries in all
        self.last_error: BaseException | None = None
        self.holds = 0                       # control steps with no action to execute
        self.stale = 0                       # control steps past the end of the current chunk
        self.pipelined = 0                   # control steps taken while a query was in flight (asynchronous mode)
        self.asynchronous = asynchronous
        self._pool = ThreadPoolExecutor(1, thread_name_prefix="policy") if asynchronous else None
        self._pending = None                 # (future, observation step, instruction, pose)

    @staticmethod
    def start_pose(env: SimEnv) -> None:
        """Move the arm to DROID's reset posture (where DROID episodes start)."""
        env.data.qpos[env.ids.arm_qpos] = DROID_HOME
        env.q_cmd = DROID_HOME.copy()
        env.grip_cmd = 0.0
        env.data.qvel[:] = 0
        import mujoco
        mujoco.mj_forward(env.model, env.data)

    # ---- observations
    def _need_frame(self, step: int) -> bool:
        return self.cameras is not None and any((step + lag) % self.period == 0 for lag in self.lags)

    def frame(self, step: int) -> dict[str, np.ndarray]:
        """Render (once) and cache both scene cameras at a control step."""
        f = self.frames.get(step)
        if f is None:
            f = {cam: self.cameras.render(self.env.data, cam) for cam in ("exterior", "wrist")}
            self.frames[step] = f
            keep = step - 2 * max(self.lags + [self.period])
            for k in [k for k in self.frames if k < keep]:
                del self.frames[k]
        return f

    def instruction(self) -> str:
        text = self.instruction_fn() if self.instruction_fn else "Put the object in the bin"
        if self.max_words:
            text = truncate_instruction(text, self.max_words)
        return text[: int(self.max_chars)] if self.max_chars else text

    def _request(self, step: int) -> tuple[dict, str]:
        images = {}
        if self.cams:
            self.frame(step)
            for name in self.cams:
                shots = []
                for lag in self.lags:
                    k = max((s for s in self.frames if s <= step - lag), default=min(self.frames))
                    shots.append(base64.b64encode(encode_jpeg(self.frames[k][self.scene_cam[name]], self.jpeg_quality)).decode())
                images[name] = shots
        state = {g: scene_state(self.env, g) for g in (self.inputs.get("state_groups") or {})}
        instruction = self.instruction()
        return {"images": images, "state": state, "instruction": instruction, **self.extra_body}, instruction

    # ---- queries
    def _call(self, body: dict) -> tuple[dict, float]:
        last = None
        for _ in range(1 + self.retries):
            t0 = time.perf_counter()
            try:
                return self.predict(body), (time.perf_counter() - t0) * 1000
            except Exception as e:  # noqa: BLE001 - retried, then counted as a miss by the caller
                last = e
        raise last  # type: ignore[misc]

    def _accept(self, resp: dict, ms: float, obs_step: int, instruction: str, pose) -> dict:
        acts = resp.get("actions") or {}
        h = int(resp.get("action_horizon") or self.horizon)
        self.actions = {g: _rows(v, h) for g, v in acts.items()}
        self.pose = pose
        self.query_step = obs_step
        self.misses = 0
        timing = resp.get("timing_ms") or {}
        info = {"step": obs_step, "applied_at": self.env.steps, "ms": round(ms, 1), "server_ms": timing.get("total"),
                "device_ms": timing.get("device"), "instruction": instruction}
        self.calls.append(info)
        self.last_query = info
        return info

    def _miss(self, error: BaseException) -> None:
        self.misses += 1
        self.failures += 1
        self.last_error = error
        if self.misses >= self.max_misses:
            raise PolicyServerLost(f"{self.misses} queries in a row failed; the last: {type(error).__name__}: {error}") from error

    def _pose(self):
        return (self.env.tcp_pos().copy(), float(self.env.gripper_yaw())) if not self.joints else None

    def step(self) -> dict | None:
        """Advance one control step. Returns the query info if a new chunk took over this step.

        Synchronous mode waits for every query (deterministic; used for evaluation). Asynchronous mode (realtime
        streaming) keeps executing the current chunk while the next query is in flight, then joins the new chunk at
        the step matching its observation time."""
        env = self.env
        step = env.steps
        info = None
        if self._need_frame(step):
            self.frame(step)
        due = self.actions is None or step - self.query_step >= self.period
        if not self.asynchronous:
            if due:
                body, instruction = self._request(step)
                pose = self._pose()
                try:
                    resp, ms = self._call(body)
                    info = self._accept(resp, ms, step, instruction, pose)
                except PolicyServerLost:
                    raise
                except Exception as e:  # noqa: BLE001
                    self._miss(e)
        else:
            if self._pending is not None and (self._pending[0].done() or self.actions is None):
                fut, obs_step, instruction, pose = self._pending
                self._pending = None
                try:
                    resp, ms = fut.result()
                    info = self._accept(resp, ms, obs_step, instruction, pose)
                except Exception as e:  # noqa: BLE001
                    self._miss(e)
            if due and self._pending is None and info is None:
                body, instruction = self._request(step)
                self._pending = (self._pool.submit(self._call, body), step, instruction, self._pose())
                if self.actions is None:         # nothing to execute yet: wait for the first chunk
                    fut, obs_step, instruction, pose = self._pending
                    self._pending = None
                    try:
                        resp, ms = fut.result()
                        info = self._accept(resp, ms, obs_step, instruction, pose)
                    except Exception as e:  # noqa: BLE001
                        self._miss(e)
            if self._pending is not None:
                self.pipelined += 1
        self._apply(step)
        return info

    # ---- actions
    def _apply(self, step: int) -> None:
        env = self.env
        if self.actions is None:                 # no chunk yet: hold where the arm is
            self.holds += 1
            env.step_joints(env.q_cmd, env.grip_cmd)
            return
        j = step - self.query_step
        i, frac = divmod(j, self.spa)
        if self.joints:
            q = self.actions["joint_position"]
        else:
            q = np.concatenate([self.actions["tcp_delta"], self.actions["yaw_delta"]], axis=1)
        n = len(q)
        if i >= n:                               # past the chunk: keep its last target until the next one comes
            self.stale += 1
        a, b = q[min(i, n - 1)], q[min(i + 1, n - 1)]
        target = a + (b - a) * (frac / self.spa)
        if self.joints:
            g = self.actions.get("gripper_position")
            grip = float(g[min(i, n - 1)][0]) if g is not None else env.grip_cmd
            env.step_joints(target, float(np.clip(grip, 0.0, 1.0)))
        else:
            tcp, yaw = self.pose
            grip = 1.0 if float(self.actions["gripper"][min(i, n - 1)][0]) > 0.5 else 0.0
            env.step_ee(tcp + target[:3], yaw + float(target[3]), grip)

    def counters(self) -> dict:
        ms = [c["ms"] for c in self.calls]
        server = [c["server_ms"] for c in self.calls if c["server_ms"] is not None]
        device = [c["device_ms"] for c in self.calls if c["device_ms"] is not None]

        def pct(v):
            return {"p50": round(float(np.percentile(v, 50)), 1), "p95": round(float(np.percentile(v, 95)), 1),
                    "max": round(float(max(v)), 1)} if v else None

        return {"queries": len(self.calls) + self.failures, "answered": len(self.calls), "failed": self.failures,
                "holds": self.holds, "stale": self.stale, "pipelined": self.pipelined, "latency_ms": {"client": pct(ms), "server": pct(server),
                                                                        "device": pct(device)}}

    def close(self) -> None:
        if self._pool is not None:
            self._pool.shutdown(wait=True, cancel_futures=True)
            self._pool = None


# ---------------------------------------------------------------------------------------------------- GR00T N1.7
class Gr00tClient:
    def __init__(self, url: str | None = None, timeout: float = 15.0):
        self.url = (url or DEFAULT_URL).rstrip("/")
        self.http = httpx.Client(timeout=timeout)

    def health(self) -> dict:
        r = self.http.get(f"{self.url}/health")
        r.raise_for_status()
        return r.json()

    def predict_body(self, body: dict) -> dict:
        """POST a contract /predict body as it is; one retry on a server error or a dropped connection."""
        last = None
        for attempt in range(2):     # one retry
            try:
                r = self.http.post(f"{self.url}/predict", json=body)
                if r.status_code == 200:
                    return r.json()
                last = f"HTTP {r.status_code}: {r.text[:300]}"
                if r.status_code < 500:
                    break
            except httpx.HTTPError as e:
                last = f"{type(e).__name__}: {e}"
        raise Gr00tError(f"GR00T at {self.url} failed: {last}")

    def predict(self, images: dict[str, list[bytes]], state: dict, instruction: str, seed: int = 42) -> dict:
        body = {
            "images": {k: [base64.b64encode(b).decode() for b in v] for k, v in images.items()},
            "state": {k: [float(x) for x in v] for k, v in state.items()},
            "instruction": instruction,
            "seed": int(seed),
        }
        return self.predict_body(body)

    def close(self) -> None:
        self.http.close()


class Gr00tController(ContractController):
    """`ContractController` with GR00T N1.7's DROID inputs, its client's own retry, and the Robot Lab's default task."""

    def __init__(self, env: SimEnv, client: Gr00tClient, cameras: Cameras, requery: int = 8,
                 seed: int = 42, instruction_fn=None, asynchronous: bool = False):
        super().__init__(env, DROID_INPUTS, lambda body: self.client.predict_body(body), cameras, requery=requery,
                         instruction_fn=instruction_fn, asynchronous=asynchronous, extra_body={"seed": int(seed)},
                         retries=0, max_misses=10**9)
        self.client = client
        self.seed = seed

    def step(self) -> dict | None:
        """As before the generalisation: a failed query is the caller's error (Gr00tError), never a silent hold."""
        before = self.failures
        info = super().step()
        if self.failures > before:
            e = self.last_error
            raise e if isinstance(e, Gr00tError) else Gr00tError(f"GR00T at {self.client.url} failed: {e}")
        return info


# ------------------------------------------------------------------------------------------------------ an episode
def served_episode(program, inputs: dict, predict: Callable[[dict], dict], *, seed: int = 0, seconds: float | None = None,
                   task_check: bool = False, requery: int | None = None, asynchronous: bool = True,
                   video_every: int = 0) -> dict:
    """One episode of the program's scene driven by a served policy (`ContractController`), for its full length
    (`max_steps`) or `seconds`. A smoke test: it reports what ran (steps, queries, latencies, holds) and errors, and
    whether the program's tasks were done only with `task_check` (v3 D10). `video_every` > 0 keeps the exterior
    camera every that many control steps in `frames`."""
    from .demos import instruction, max_steps
    from .env import DT

    env = SimEnv(program, seed=seed)
    layout = env.layout
    need_cams = bool(inputs.get("cameras")) or video_every > 0
    cams = Cameras(env.model) if need_cams else None
    if "joint_position" in (inputs.get("action_groups") or {}):
        ContractController.start_pose(env)       # absolute joint policies (DROID) start from DROID's posture
    ctrl = ContractController(env, inputs, predict, cams if inputs.get("cameras") else None, requery=requery,
                              asynchronous=asynchronous,
                              instruction_fn=lambda: instruction(layout, env.monitor.index)
                              if env.monitor.task is not None else "Go back to the start")
    limit = int(seconds / DT) if seconds else max_steps(layout)
    frames: list[np.ndarray] = []
    error = None
    t0 = time.perf_counter()
    try:
        for k in range(limit):
            ctrl.step()
            if video_every and k % video_every == 0:
                frames.append(cams.render(env.data, "exterior"))
    except PolicyServerLost as e:
        error = str(e)
    finally:
        ctrl.close()
        if cams is not None:
            cams.close()
    out = {"seed": seed, "steps": env.steps, "of": limit, "seconds": round(env.t, 2),
           "wall_s": round(time.perf_counter() - t0, 2), "error": error, **ctrl.counters(),
           "success": bool(env.success()) if task_check else None, "frames": frames}
    if task_check:
        out["tasks"] = {"done": int(sum(env.in_target(t) for t in env.final_tasks())), "of": len(env.final_tasks())}
    return out
