import json

from app import main
from scripts import make_audio

DATA = json.loads((main.HERE / "lines.json").read_text(encoding="utf-8"))
QUESTIONS = json.loads((main.HERE / "questions.json").read_text(encoding="utf-8"))


def test_every_question_line_has_something_to_say():
    parts = {"question", "answer"} | {f"{k}-{kind}" for k in ("k1", "k2", "k3") for kind in ("followup", "missing")}
    assert {q["id"]: parts for q in QUESTIONS} == {name: set(lines) for name, lines in DATA["questions"].items()}


def test_lines_are_short_enough():
    assert all(0 < len(text) <= 400 for text in make_audio.all_lines(DATA).values())


def test_unchanged_clips_are_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(make_audio, "ROOT", tmp_path)
    monkeypatch.setattr(make_audio, "DONE", tmp_path / "done.json")
    recorded = []

    def fake(item):
        item["path"].write_bytes(b"mp3")
        recorded.append(item["settings"]["text"])

    monkeypatch.setattr(make_audio, "record", fake)
    clip = lambda text: make_audio.job(tmp_path, "a", text, "any-model", "voice", {"pace": 1})
    for text in ("one", "one", "two"):
        make_audio.run([clip(text)], yes=False)
    assert recorded == ["one", "two"]
