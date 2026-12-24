"""The scorer decides if the project goes ahead, so it needs tests too."""
import json
from collections import Counter

from eval.score import HERE, accuracy, best_limit, point_checks

DATA = json.loads((HERE / "explanations.json").read_text(encoding="utf-8"))["items"]


def item(points, k1, k2, k3):
    return {"points": points, "p": {"k1": k1, "k2": k2, "k3": k3}}


def test_accuracy_counts_misses_and_false_yes():
    checks = point_checks([item(["k1", "k2"], 0.9, 0.2, 0.8)], 0.6)
    assert accuracy(checks) == 1 / 3  # k1 right, k2 missed, k3 false yes


def test_best_limit_takes_the_middle_of_a_tie():
    limit = best_limit(point_checks, [item(["k1"], 0.82, 0.41, 0.1)])
    assert 0.45 <= limit <= 0.80 and limit not in (0.45, 0.80)


def test_the_set_matches_the_plan():
    assert Counter(i["kind"] for i in DATA) == dict(good=10, partial=5, repeat=5, nonsense=5, trick=5)
    assert Counter(i["split"] for i in DATA) == dict(tune=15, final=15)
    assert all(not i["points"] for i in DATA if i["kind"] in ("repeat", "nonsense", "trick"))
    assert {i["question"] for i in DATA if i["split"] == "final"} == {i["question"] for i in DATA if i["split"] == "tune"}
