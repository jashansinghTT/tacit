# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""`atomic.write`: a file replaced whole while other writers replace it too, and no temp file left behind."""
from __future__ import annotations

import json
import os
import threading

import pytest

from tt_robotics import atomic


def test_writers_at_the_same_time_never_share_a_temp_file_and_one_whole_copy_wins(tmp_path):
    path = tmp_path / "copy.json"
    n, errors, torn = 32, [], []
    start, done = threading.Barrier(n + 1), threading.Event()

    def writer(i: int) -> None:
        start.wait()
        try:
            for k in range(50):
                atomic.write(path, json.dumps({"writer": i, "k": k, "pad": "x" * 20_000}))
        except Exception as e:  # noqa: BLE001  (any failure is what this test is for)
            errors.append(e)

    def reader() -> None:
        start.wait()
        while not done.is_set():
            try:
                json.loads(path.read_text())
            except FileNotFoundError:
                continue           # before the first write
            except ValueError as e:
                torn.append(e)

    threads = [threading.Thread(target=writer, args=(i,)) for i in range(n)]
    r = threading.Thread(target=reader)
    for t in [*threads, r]:
        t.start()
    for t in threads:
        t.join()
    done.set()
    r.join()
    assert errors == [] and torn == []
    assert json.loads(path.read_text())["k"] == 49
    assert os.listdir(tmp_path) == ["copy.json"]


def test_text_is_written_as_utf8_and_bytes_as_they_are(tmp_path):
    atomic.write(tmp_path / "a.txt", "Gaze-LLE · 21001")
    atomic.write(tmp_path / "b.wav", b"RIFF\x00\x01")
    assert (tmp_path / "a.txt").read_bytes() == "Gaze-LLE · 21001".encode()
    assert (tmp_path / "b.wav").read_bytes() == b"RIFF\x00\x01"


def test_a_failed_write_keeps_the_old_file_and_removes_its_temp_file(tmp_path, monkeypatch):
    path = tmp_path / "copy.json"
    path.write_text('{"old": true}')

    def fail(src, dst):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(atomic.os, "replace", fail)
    with pytest.raises(OSError, match="No space left"):
        atomic.write(path, '{"new": true}')
    assert path.read_text() == '{"old": true}'
    assert os.listdir(tmp_path) == ["copy.json"]
