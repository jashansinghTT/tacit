import pytest

from tacit_sim import task
from tacit_sim.control import Cancelled
from tacit_sim.evaluate import FAILURE_CATEGORIES, evaluate, failure_category, table
from tacit_sim.task import TaskError


@pytest.mark.parametrize("reason, cat", [
    ("timed out during pick bolt", "timeout_pick"),
    ("timed out during place left bin", "timeout_place"),
    ("timed out during put down cup", "timeout_place"),
    ("dropped the bracket off the table", "dropped"),
    ("the bolt is not in the right bin", "wrong_place"),
    ("did not finish the program", "incomplete"),
    ("tracking error 3.1 cm", "tracking"),
    ("could not reach the start of the path", "unreachable"),
    ("sim error: RuntimeError: boom", "sim_error"),
    ("stopped", "stopped"),
    ("something new", "other"),
])
def test_failure_taxonomy_covers_runner_reasons(reason, cat):
    assert failure_category(reason, False) == cat
    assert cat in FAILURE_CATEGORIES
    assert failure_category(None, True) is None


def test_parallel_equals_serial(sort2):
    spec = task.v1_spec(sort2)  # DECISIONS 36: privileged, nominal, no DART: a few episodes never depend on luck
    serial = evaluate(spec, "scripted", splits=["val", "test_id"], episodes=3, workers=1)
    parallel = evaluate(spec, "scripted", splits=["val", "test_id"], episodes=3, workers=3)
    assert serial["episodes"] == parallel["episodes"]
    assert [s["k"] for s in serial["splits"]] == [3, 3]
    assert [r["seed"] for r in serial["episodes"]] == [2_000_000, 2_000_001, 2_000_002,
                                                     3_000_000, 3_000_001, 3_000_002]


@pytest.mark.slow
def test_policy_against_scripted_baseline_is_paired(tmp_path, sort2, tiny_policy):
    spec = task.default_spec(sort2)
    path = tiny_policy["train"]["policy_path"]
    seen = []
    res = evaluate(spec, path, splits=["test_id"], episodes=2, workers=2, baseline="scripted",
                   out_dir=tmp_path / "ev", on_episode=lambda i, n, r: seen.append((i, n)))
    s = res["splits"][0]
    assert s["n"] == 2 and s["baseline"]["n"] == 2 and s["baseline"]["k"] == 2
    t = s["paired"]["table"]
    assert t["a"] + t["b"] + t["c"] + t["d"] == 2
    assert s["paired"]["diff"] == pytest.approx(s["rate"] - s["baseline"]["rate"])
    assert sum(s["failures"].values()) == s["n"] - s["k"]
    assert seen[-1] == (4, 4)
    assert (tmp_path / "ev" / "eval.json").exists()
    lines = (tmp_path / "ev" / "episodes.csv").read_text().splitlines()
    assert lines[0].startswith("split,arm,seed,success") and len(lines) == 5
    out = table(res)
    assert "test-id" in out and "McNemar p" in out
    # Same thread count in and out of worker processes: identical episodes.
    serial = evaluate(spec, path, splits=["test_id"], episodes=2, workers=1)
    assert [r for r in res["episodes"] if r["arm"] == "target"] == serial["episodes"]


def test_held_out_split_needs_its_variation(sort2):
    with pytest.raises(TaskError, match="held-out"):
        evaluate(task.v1_spec(sort2), "scripted", splits=["test_ood"], episodes=1, workers=1)


def test_held_out_split_runs_on_its_own_seeds_and_variation(sort2):
    res = evaluate(task.default_spec(sort2), "scripted", splits=["test_id", "test_ood"], episodes=2, workers=2)
    assert [s["name"] for s in res["splits"]] == ["test_id", "test_ood"]
    assert [r["seed"] for r in res["episodes"] if r["split"] == "test_ood"] == [4_000_000, 4_000_001]


def test_unknown_target(sort2):
    with pytest.raises(ValueError, match="policy file"):
        evaluate(task.default_spec(sort2), "nonsense", episodes=1, workers=1)


def test_stop_cancels(sort2):
    with pytest.raises(Cancelled):
        evaluate(task.default_spec(sort2), "scripted", episodes=4, workers=2, stop=lambda: True)
    with pytest.raises(Cancelled):
        evaluate(task.default_spec(sort2), "scripted", episodes=4, workers=1, stop=lambda: True)
