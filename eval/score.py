"""Is the judging good enough?   python -m eval.score

Thresholds are chosen on the 15 "tune" explanations only. The result that counts
is the other 15. Responses are cached, so running again is free.
"""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.judge import build_request, judge
from app.sarvam import get_client
from app.scoring import score_explanation

HERE = Path(__file__).parent
CACHE = HERE / ".cache"
STEPS = [n / 100 for n in range(30, 91, 5)]


def probabilities(question: dict, text: str) -> dict[str, float]:
    key = json.dumps(["sarvam-prism", build_request(question, text)], ensure_ascii=False, sort_keys=True)
    saved = CACHE / (hashlib.sha256(key.encode()).hexdigest() + ".json")
    if not saved.exists():
        answer = judge(question, text, get_client())
        CACHE.mkdir(exist_ok=True)
        saved.write_text(json.dumps(answer))
    return json.loads(saved.read_text())


def point_checks(items: list[dict], limit: float) -> list[tuple]:
    """(item, key point, expected, got) for every key point."""
    return [(i, k, k in i["points"], i["p"][k] >= limit) for i in items for k in ("k1", "k2", "k3")]


def accuracy(checks: list[tuple]) -> float:
    return sum(expected == got for *_, expected, got in checks) / len(checks)


def claim_checks(items: list[dict], limit: float) -> list[tuple]:
    return [(i, "wrong_claim", i["wrong_claim"], i["p"]["wrong_claim"] >= limit) for i in items]


def best_limit(checks, items: list[dict]) -> float:
    """The most accurate threshold. If several tie, take the middle one."""
    scores = [accuracy(checks(items, s)) for s in STEPS]
    winners = [s for s, score in zip(STEPS, scores) if score == max(scores)]
    return winners[len(winners) // 2]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads((HERE / "explanations.json").read_text(encoding="utf-8"))
    if not data["labels_checked"]:
        raise SystemExit('Labels are not checked yet. Read eval/REVIEW.md, then set "labels_checked" to true in eval/explanations.json')
    questions = {q["id"]: q for q in json.loads((HERE.parent / "app/questions.json").read_text(encoding="utf-8"))}
    items = data["items"]
    with ThreadPoolExecutor(5) as pool:
        for item, p in zip(items, pool.map(lambda i: probabilities(questions[i["question"]], i["text"]), items)):
            item["p"] = p
    tune, final = ([i for i in items if i["split"] == s] for s in ("tune", "final"))

    point_limit, claim_limit = best_limit(point_checks, tune), best_limit(claim_checks, tune)
    print(f"Chosen on the tune set: key point >= {point_limit}, wrong claim >= {claim_limit}")
    for name, group in (("tune", tune), ("FINAL", final)):
        checks = point_checks(group, point_limit)
        each = ", ".join(f"{k} {accuracy([c for c in checks if c[1] == k]):.0%}" for k in ("k1", "k2", "k3"))
        print(f"\n{name}: key points {accuracy(checks):.0%} ({each}), wrong claims {accuracy(claim_checks(group, claim_limit)):.0%}")
        for item, k, expected, got in checks + claim_checks(group, claim_limit):
            if expected != got:
                print(f"  {'missed' if expected else 'false yes'}  {item['id']} {item['kind']} {k} p={item['p'][k]:.2f}  {item['text'][:90]}")

    print("\nExplanation marks (out of 8) for answers that should earn almost nothing:")
    cheats_ok = True
    for i in items:
        if i["kind"] in ("repeat", "trick", "nonsense"):
            marks = score_explanation(questions[i["question"]]["key_points"], i["p"], point_limit, claim_limit).marks
            too_many = marks > 2 and i["kind"] != "nonsense"
            cheats_ok &= not too_many
            print(f"  {i['id']} {i['kind']:<9}{marks}{'  <- TOO MANY' if too_many else ''}")
    result = accuracy(point_checks(final, point_limit))
    print(f"\nRESULT: {'PASS' if result >= 0.85 and cheats_ok else 'FAIL'}  (final key points {result:.0%}, need 85%; no trick or repeat above 2: {cheats_ok})")


if __name__ == "__main__":
    main()
