# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Chip holders and claims (DEVSTACK-680.3): what the driver's pid lists, /proc and docker say, read the way
`chips.holders()` reads them on a QuietBox 2, and claims that refuse a held chip and end with their process."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time

import pytest

from tt_robotics.robotics import chips

VISION = "a" * 64
GROOT = "b" * 64


@pytest.fixture()
def box(tmp_path, monkeypatch):
    """Four chips; chip 0 open by the vision co-host's process, chip 1 given to a container that has not opened it,
    chip 2 open by a plain process, chip 3 free; the telemetry server reads all four."""
    dev, kmd, proc = tmp_path / "dev", tmp_path / "kmd", tmp_path / "proc"
    for n in range(4):
        (dev / str(n)).parent.mkdir(parents=True, exist_ok=True)
        (dev / str(n)).write_text("")
        (kmd / str(n)).mkdir(parents=True)
    (dev / "by-id").mkdir()
    (proc).mkdir()
    (proc / "stat").write_text("cpu  1 2 3\nbtime 1800000000\n")

    def process(pid, argv, container=None, start_ticks=100):
        d = proc / str(pid)
        d.mkdir()
        (d / "cmdline").write_bytes(b"\0".join(a.encode() for a in argv) + b"\0")
        (d / "comm").write_text(argv[0][:15])
        (d / "stat").write_text(f"{pid} ({argv[0][:15]}) S " + " ".join(["0"] * 18) + f" {start_ticks} 0 0\n")
        (d / "cgroup").write_text(f"0::/system.slice/docker-{container}.scope\n" if container else "0::/user.slice/x.scope\n")

    process(10, ["/tt-telemetry/build/bin/tt_telemetry_server", "--port=18080"])
    process(20, ["python", "-m", "tt_cohost.launch"], container=VISION)
    process(30, ["/usr/bin/python3", "my_experiment.py"])
    pids = {0: [10, 20, 20], 1: [10], 2: [10, 30], 3: [10]}
    for n, ps in pids.items():
        (kmd / str(n) / "pids").write_text("".join(f"{p}\n" for p in ps))
    containers = [
        {"Id": VISION, "Name": "/tt-model-cohost-vision-p150", "State": {"StartedAt": "2026-12-10T02:22:15.123Z"},
         "Config": {"Labels": {"org.tenstorrent.tt-model": "cohost-vision", "org.tenstorrent.tt-model.devices": "0"}},
         "HostConfig": {"Devices": [{"PathOnHost": "/dev/tenstorrent/0"}]}},
        {"Id": GROOT, "Name": "/funny_wescoff", "State": {"StartedAt": "2026-12-10T18:00:00Z"},
         "Config": {"Labels": {"org.tenstorrent.tt-model": "gr00t-n1.7-3b-p150"}},
         "HostConfig": {"Devices": [{"PathOnHost": "/dev/tenstorrent/1"}]}},
        {"Id": "c" * 64, "Name": "/tt_studio_backend_api_dev", "State": {"StartedAt": "2026-12-09T17:00:00Z"},
         "Config": {"Labels": {}}, "HostConfig": {"Devices": [{"PathOnHost": "/dev/tenstorrent"}]}},
    ]
    monkeypatch.setattr(chips, "DEV", dev)
    monkeypatch.setattr(chips, "KMD", kmd)
    monkeypatch.setattr(chips, "PROC", proc)
    monkeypatch.setattr(chips, "LOCKS", tmp_path / "locks")
    (tmp_path / "locks").mkdir()
    monkeypatch.setattr(chips, "_containers", lambda: containers)
    return {"tmp": tmp_path, "containers": containers, "kmd": kmd}


def test_holders_name_the_model_the_container_and_the_process_and_leave_watchers_out(box):
    w: dict = {}
    h = chips.holders(watchers=w)
    assert sorted(h) == [0, 1, 2, 3]
    assert (h[0].kind, h[0].name, h[0].model, h[0].pid) == ("model", "tt-model-cohost-vision-p150", "cohost-vision", 20)
    assert h[0].since == "2026-12-10T02:22:15Z"
    assert (h[1].kind, h[1].name, h[1].pid) == ("model", "funny_wescoff", None)       # given the chip, not opened yet
    assert (h[2].kind, h[2].name, h[2].pid) == ("process", "/usr/bin/python3 my_experiment.py", 30)
    assert h[3] is None                                                                  # telemetry and TT Studio's mapping of the whole directory hold nothing
    assert w == {0: ["tt_telemetry_server"], 1: ["tt_telemetry_server"], 2: ["tt_telemetry_server"], 3: ["tt_telemetry_server"]}
    assert chips.free() == [3]
    assert h[0].to_dict()["chip"] == 0 and "cohost-vision" in h[0].describe()


def test_what_cannot_be_seen_reads_as_held(box, monkeypatch):
    monkeypatch.setattr(chips, "_containers", lambda: None)
    h = chips.holders()
    assert h[3].kind == "unknown" and "docker did not answer" in h[3].name
    assert h[0].kind == "container" and h[0].pid == 20                                  # the driver still shows who has it open
    monkeypatch.setattr(chips, "_containers", lambda: box["containers"])
    monkeypatch.setattr(chips, "KMD", box["tmp"] / "no-driver-lists")
    h = chips.holders()
    assert h[0].kind == "model" and h[3].kind == "unknown" and "driver lists no processes" in h[3].name


def test_a_claim_takes_free_chips_and_refuses_a_held_one_naming_it(box):
    with chips.claim([3], "train cartpole") as c:
        assert c.chips == [3]
        h = chips.holders()[3]
        assert (h.kind, h.name, h.pid, h.ours) == ("claim", "train cartpole", os.getpid(), True)
    assert chips.holders()[3] is None                                                    # released on exit
    with pytest.raises(chips.ChipBusy) as e:
        chips.claim([2, 3], "train cartpole")
    assert list(e.value.busy) == [2] and "my_experiment.py" in str(e.value)
    assert chips.holders()[3] is None                                                    # a refused claim keeps nothing
    with chips.claim([1], "train --take-chips", allow={1}):
        pass
    with pytest.raises(chips.NoSuchChip) as e:
        chips.claim([7], "x")
    assert e.value.missing == [7] and e.value.present == [0, 1, 2, 3]


CLAIMER = """
import sys, time
from pathlib import Path
from tt_robotics.robotics import chips
chips.DEV, chips.KMD, chips.LOCKS, chips.PROC = (Path(a) for a in sys.argv[1:5])
chips._containers = lambda: []
c = chips.claim([3], "train pendulum")
print("claimed", flush=True)
time.sleep(60)
"""


def test_a_claim_from_another_process_blocks_until_that_process_dies(box):
    t = box["tmp"]
    p = subprocess.Popen([sys.executable, "-c", CLAIMER, str(t / "dev"), str(box["kmd"]), str(t / "locks"), str(t / "proc")], stdout=subprocess.PIPE,
                         text=True)
    try:
        assert p.stdout.readline().strip() == "claimed"
        with pytest.raises(chips.ChipBusy) as e:
            chips.claim([3], "train cartpole")
        assert (e.value.busy[3].kind, e.value.busy[3].name, e.value.busy[3].pid) == ("claim", "train pendulum", p.pid)
        assert chips.holders()[3].pid == p.pid
    finally:
        p.send_signal(signal.SIGKILL)
        p.wait()
    time.sleep(0.05)
    with chips.claim([3], "train cartpole"):                                               # the claim died with its process
        pass


def test_a_container_named_by_its_cgroup_but_unknown_to_docker_is_still_a_holder(box, monkeypatch):
    monkeypatch.setattr(chips, "_containers", lambda: [c for c in box["containers"] if c["Id"] != VISION])
    h = chips.holders()[0]
    assert (h.kind, h.name, h.pid) == ("container", VISION[:12], 20)


def test_the_real_box_is_read_without_opening_a_chip():
    """On any machine: holders() only lists directories and reads /proc; it never opens /dev/tenstorrent/N."""
    before = {os.readlink(f"/proc/self/fd/{fd}") for fd in os.listdir("/proc/self/fd") if os.path.exists(f"/proc/self/fd/{fd}")}
    h = chips.holders()
    after = {os.readlink(f"/proc/self/fd/{fd}") for fd in os.listdir("/proc/self/fd") if os.path.exists(f"/proc/self/fd/{fd}")}
    assert not {x for x in after - before if x.startswith("/dev/tenstorrent")}
    assert sorted(h) == chips.chip_ids()
    json.dumps({c: (x.to_dict() if x else None) for c, x in h.items()})


def test_get_chips_lists_holders_watchers_and_sysfs_facts(box, tmp_path, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from tt_robotics.robotics import chips_api

    sysfs = tmp_path / "sys"
    for n in range(4):
        d = sysfs / f"tenstorrent!{n}"
        (d / "device" / "hwmon" / "hwmon6").mkdir(parents=True)
        (d / "tt_card_type").write_text("p300c\n")
        (d / "tt_fw_bundle_ver").write_text("19.17.1.0\n")
        (d / "device" / "hwmon" / "hwmon6" / "temp1_input").write_text(f"{46000 + n * 100}\n")
        (d / "device" / "hwmon" / "hwmon6" / "power1_input").write_text("31000000\n")
    monkeypatch.setattr(chips, "SYSFS", sysfs)
    app = FastAPI()
    app.include_router(chips_api.router)
    r = TestClient(app).get("/api/robotics/chips")
    assert r.status_code == 200
    got = r.json()["chips"]
    assert [c["id"] for c in got] == [0, 1, 2, 3] and [c["free"] for c in got] == [False, False, False, True]
    assert got[0]["holder"] == {"chip": 0, "kind": "model", "name": "tt-model-cohost-vision-p150", "pid": 20,
                                "since": "2026-12-10T02:22:15Z", "ours": False, "model": "cohost-vision"}
    assert got[3] == {"id": 3, "free": True, "holder": None, "watchers": ["tt_telemetry_server"], "card": "p300c",
                      "firmware": "19.17.1.0", "temp_c": 46.3, "power_w": 31.0}
    assert "/api/robotics/chips" in app.openapi()["paths"]
