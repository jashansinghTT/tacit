# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""The suite's own arithmetic and contract detection, checked without an app (so a wrong helper cannot pass a flow)."""
from __future__ import annotations

import httpx
import pytest

import qa

pytestmark = pytest.mark.offline


@pytest.mark.parametrize("k,n,lo,hi", [
    (11, 50, 0.128, 0.352),    # research/robot.md (Hyunggi's table)
    (20, 20, 0.839, 1.0),      # 20/20 cannot tell 85% from perfect
    (90, 100, 0.826, 0.945),   # "robot-ready" example in robot.md (e)
    (0, 100, 0.0, 0.037),
])
def test_wilson_matches_published_values(k, n, lo, hi):
    a, b = qa.wilson(k, n)
    assert round(a, 3) == pytest.approx(lo, abs=1e-3) and round(b, 3) == pytest.approx(hi, abs=1e-3)


def test_check_rate_accepts_fractions_and_percentages():
    lo, hi = qa.wilson(93, 100)
    qa.check_rate({"k": 93, "n": 100, "rate": 0.93, "ci": [lo, hi]}, "fraction", n=100)
    qa.check_rate({"k": 93, "n": 100, "rate": 93.0, "ci": [lo * 100, hi * 100]}, "percent", n=100)


def test_check_rate_rejects_a_normal_interval_and_wrong_n():
    with pytest.raises(AssertionError, match="Wilson"):
        qa.check_rate({"k": 20, "n": 20, "rate": 1.0, "ci": [1.0, 1.0]}, "wald")
    lo, hi = qa.wilson(19, 20)
    with pytest.raises(AssertionError, match="asked for 100"):
        qa.check_rate({"k": 19, "n": 20, "rate": 0.95, "ci": [lo, hi]}, "short", n=100)


def _resp(status: int, path: str, body, method: str = "GET") -> httpx.Response:
    return httpx.Response(status, json=body, request=httpx.Request(method, "http://x" + path))


def test_route_missing_tells_a_missing_route_from_a_missing_resource():
    # the SPA catch-all: unknown /api path echoes the path
    assert qa.route_missing(_resp(404, "/api/pipeline", {"error": {"code": "not_found", "message": "/api/pipeline"}}))
    # unknown POST under the GET catch-all
    assert qa.route_missing(_resp(405, "/api/jobs/job_x/cancel", {"detail": "Method Not Allowed"}, "POST"))
    assert qa.route_missing(_resp(404, "/api/x", {"detail": "Not Found"}))
    # a real route saying the resource does not exist
    assert not qa.route_missing(_resp(404, "/api/jobs/job_zz", {"error": {"code": "not_found", "message": "no job job_zz"}}))
    assert not qa.route_missing(_resp(409, "/api/v2/robot/exports", {"error": {"code": "consent_required"}}))


def test_find_id_digs_through_results():
    assert qa.find_id({"skill": {"id": "sk_ab12"}, "job_id": "job_9"}, "sk") == "sk_ab12"
    assert qa.find_id([{"x": 1}, {"run_id": "tr_3jd9"}], "tr") == "tr_3jd9"
    assert qa.find_id({"id": "ds_1"}, "sk") is None


def test_error_card_rejects_raw_exceptions():
    good = {"cause": "GR00T N1.7 on chip 3 is not answering", "detail": "", "evidence": "ConnectError (log line 212)",
            "consequence": "Evaluate stopped after 0 of 20 trials.", "actions": [], "log_path": "/x/job.log"}
    qa.check_error_card(good)
    with pytest.raises(AssertionError, match="lacks"):
        qa.check_error_card({"cause": "x"})
    with pytest.raises(AssertionError, match="classified"):
        qa.check_error_card({**good, "cause": "Traceback (most recent call last): ..."})
    with pytest.raises(AssertionError, match="object"):
        qa.check_error_card("ZeroDivisionError: division by zero")


def _riff(fmt: int, bits: int, rate: int, samples: list[float]) -> bytes:
    import struct
    if fmt == 3:
        pcm = struct.pack(f"<{len(samples)}f", *samples)
    else:
        pcm = struct.pack(f"<{len(samples)}h", *(int(x * 32767) for x in samples))
    fmt_chunk = struct.pack("<HHIIHH", fmt, 1, rate, rate * bits // 8, bits // 8, bits)
    body = b"WAVE" + b"fmt " + struct.pack("<I", 16) + fmt_chunk + b"data" + struct.pack("<I", len(pcm)) + pcm
    return b"RIFF" + struct.pack("<I", len(body)) + body


@pytest.mark.parametrize("fmt,bits", [(1, 16), (3, 32)])
def test_wav_reader_measures_length_and_level(fmt, bits):
    import math

    from test_done3_skill import _wav
    tone = [0.5 * math.sin(2 * math.pi * 440 * i / 16000) for i in range(16000)]
    seconds, db = _wav(_riff(fmt, bits, 16000, tone))
    assert seconds == pytest.approx(1.0) and db == pytest.approx(-9.03, abs=0.1)
    _, silent = _wav(_riff(fmt, bits, 16000, [0.0] * 1600))
    assert silent < -100
