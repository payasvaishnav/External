"""Turns probabilities into marks. Plain maths: no model and no network."""
from pydantic import BaseModel

from app import config


class PointResult(BaseModel):
    id: str
    marks: int
    earned: bool


class ExplanationResult(BaseModel):
    points: list[PointResult]
    wrong_claim: bool
    marks: int


def too_short(text: str) -> bool:
    return len(text.split()) < config.MIN_WORDS


def option_marks(chosen: str, answer: str) -> int:
    return config.OPTION_MARKS if chosen == answer else 0


def score_explanation(key_points: list[dict], probabilities: dict[str, float],
                      key_point_min: float | None = None, wrong_claim_min: float | None = None) -> ExplanationResult:
    """probabilities has one number per key point id, plus "wrong_claim"."""
    key_point_min = config.KEY_POINT_MIN if key_point_min is None else key_point_min
    wrong_claim_min = config.WRONG_CLAIM_MIN if wrong_claim_min is None else wrong_claim_min
    points = [PointResult(id=p["id"], marks=p["marks"], earned=probabilities[p["id"]] >= key_point_min) for p in key_points]
    wrong = probabilities["wrong_claim"] >= wrong_claim_min
    marks = sum(p.marks for p in points if p.earned) - (config.WRONG_CLAIM_COST if wrong else 0)
    return ExplanationResult(points=points, wrong_claim=wrong, marks=max(0, marks))
