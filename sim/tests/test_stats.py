# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import pytest

from tt_robotics_sim import stats


def test_wilson_known_values():
    # Hyunggi's WBC table: 11/50 has a Wilson 95% interval of [12.8, 35.2].
    lo, hi = stats.wilson(11, 50)
    assert round(100 * lo, 1) == 12.8 and round(100 * hi, 1) == 35.2
    # 20/20 cannot tell 85% from 100%: lower bound 83.9.
    lo, hi = stats.wilson(20, 20)
    assert round(100 * lo, 1) == 83.9 and hi == 1.0
    assert stats.wilson(0, 50) == (0.0, pytest.approx(0.0713, abs=1e-4))
    # The plan's 100-episode examples.
    assert [round(100 * v, 1) for v in stats.wilson(95, 100)] == [88.8, 97.8]
    assert [round(100 * v, 1) for v in stats.wilson(90, 100)] == [82.6, 94.5]
    assert stats.wilson(0, 0) == (0.0, 1.0)


def test_wilson_rejects_bad_counts():
    with pytest.raises(ValueError):
        stats.wilson(3, 2)
    with pytest.raises(ValueError):
        stats.wilson(-1, 2)


def test_clopper_pearson_is_exact_and_wider_than_wilson():
    lo, hi = stats.clopper_pearson(20, 20)
    assert hi == 1.0 and lo == pytest.approx(0.025 ** (1 / 20), abs=1e-6)   # closed form at k = n
    lo, hi = stats.clopper_pearson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(1 - 0.025 ** (1 / 10), abs=1e-6)
    lo, hi = stats.clopper_pearson(11, 50)
    wl, wh = stats.wilson(11, 50)
    assert lo < wl and hi > wh
    # Exact: each bound puts 2.5% in its tail.
    assert 1 - stats.binom_cdf(10, 50, lo) == pytest.approx(0.025, abs=1e-9)
    assert stats.binom_cdf(11, 50, hi) == pytest.approx(0.025, abs=1e-9)


def test_mcnemar_exact():
    assert stats.mcnemar_exact(0, 7) == pytest.approx(0.015625)
    assert stats.mcnemar_exact(7, 0) == pytest.approx(0.015625)
    assert stats.mcnemar_exact(0, 0) == 1.0
    assert stats.mcnemar_exact(3, 3) == 1.0
    # Hyunggi's WBC comparison: 11/50 vs 13/50 is far from significant.
    assert stats.mcnemar_exact(1, 3) == pytest.approx(0.625)


def test_paired_diff():
    target = [True] * 93 + [False] * 7
    baseline = [True] * 100
    out = stats.paired_diff(target, baseline)
    assert out["table"] == {"a": 93, "b": 0, "c": 7, "d": 0}
    assert out["diff"] == pytest.approx(-0.07)
    lo, hi = out["ci"]
    assert lo < -0.07 < hi < 0
    assert out["mcnemar_p"] == pytest.approx(0.015625)
    # Swapping the arms mirrors the interval.
    back = stats.paired_diff(baseline, target)
    assert back["ci"][0] == pytest.approx(-hi) and back["ci"][1] == pytest.approx(-lo)
    # Identical arms: no difference, interval around 0, p = 1.
    same = stats.paired_diff([True, False] * 25, [True, False] * 25)
    assert same["diff"] == 0 and same["ci"][0] < 0 < same["ci"][1] and same["mcnemar_p"] == 1.0
    with pytest.raises(ValueError):
        stats.paired_diff([True], [True, False])


def test_paired_diff_newcombe_reference():
    # ratesci's paired-contrasts vignette, cells (a, b, c, d) = (1, 1, 7, 12): MOVER-NW (Newcombe's
    # method 10) gives -0.2857 with 95% limits [-0.5069, -0.0256].
    t = [True, True] + [False] * 7 + [False] * 12
    s = [True, False] + [True] * 7 + [False] * 12
    out = stats.paired_diff(t, s)
    assert out["table"] == {"a": 1, "b": 1, "c": 7, "d": 12}
    assert out["diff"] == pytest.approx(-0.2857, abs=1e-4)
    assert out["ci"][0] == pytest.approx(-0.5069, abs=1e-4)
    assert out["ci"][1] == pytest.approx(-0.0256, abs=1e-4)


def test_sample_size():
    assert stats.sample_size(0.95, 0.05) == 73
    assert stats.sample_size(0.90, 0.05) == 139
    assert stats.sample_size(0.80, 0.05) == 246
    with pytest.raises(ValueError):
        stats.sample_size(0.9, 0)


def test_rate_shape():
    r = stats.rate(93, 100)
    assert r["k"] == 93 and r["n"] == 100 and r["rate"] == 0.93
    assert r["ci"] == [pytest.approx(0.8626, abs=1e-4), pytest.approx(0.9657, abs=1e-4)]
    assert stats.fmt_rate(r) == "93/100 = 93% (95% CI 86.3-96.6)"
