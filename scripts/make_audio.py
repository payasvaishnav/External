"""Record the external's lines, before the game and never during it.

    python -m scripts.make_audio --samples    a few short clips to choose a voice from
    python -m scripts.make_audio              every checked line, in two sets

"main" uses Sarvam's latest TTS model, named only in .env as TTS_MODEL.
"backup" uses bulbul:v4-flash, in case a main clip is missing or sounds wrong.
Lines whose text, voice and settings haven't changed are skipped.
"""
import argparse
import base64
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
from sarvamai.core.api_error import ApiError

from app.sarvam import get_client

ROOT = Path(__file__).parent.parent
AUDIO = ROOT / "app" / "static" / "audio"
DONE = ROOT / ".cache" / "audio.json"
BACKUP_MODEL = "bulbul:v4-flash"
MOODS = ("bored", "suspicious", "impressed")
BACKUP_STYLE = {"bored": {"pace": 0.85}, "suspicious": {"pace": 0.95}, "impressed": {"pace": 1.0}}
PRICE_PER_1000 = 2.0  # credits, for bulbul:v4-flash. The main set may cost more.
ASK_ABOVE = 10


def main_style() -> dict:
    return json.loads((ROOT / "private" / "moods.json").read_text(encoding="utf-8"))


def all_lines(data: dict) -> dict[str, str]:
    """clip name -> what he says"""
    say = lambda line: line if isinstance(line, str) else line["say"]
    lines = {name: say(line) for name, line in data["common"].items()}
    for question, parts in data["questions"].items():
        lines |= {f"{question}-{part}": say(line) for part, line in parts.items()}
    return lines


def job(folder: Path, name: str, text: str, model: str, speaker: str, style: dict) -> dict:
    settings = dict(text=style.get("before", "") + text, language_code="hi-IN", model=model, speaker=speaker,
                    pace=style["pace"], output_audio_codec="mp3", speech_sample_rate=24000)
    return {"path": folder / f"{name}.mp3", "settings": settings,
            "hash": hashlib.sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()}


def record(item: dict) -> str | None:
    """Returns a short problem, or None. Never prints the reply: it could name the model."""
    try:
        reply = get_client().text_to_speech.convert(**item["settings"], request_options={"timeout_in_seconds": 90, "max_retries": 2})
    except ApiError as error:
        return f"error {error.status_code}"
    except httpx.HTTPError:
        return "no answer"
    item["path"].parent.mkdir(parents=True, exist_ok=True)
    item["path"].write_bytes(base64.b64decode(reply.audios[0]))
    return None


def run(jobs: list[dict], yes: bool) -> None:
    done = json.loads(DONE.read_text()) if DONE.exists() else {}
    key = lambda j: j["path"].relative_to(ROOT).as_posix()
    todo = [j for j in jobs if done.get(key(j)) != j["hash"] or not j["path"].exists()]
    letters = sum(len(j["settings"]["text"]) for j in todo)
    cost = letters * PRICE_PER_1000 / 1000
    print(f"{len(todo)} clips to record, {len(jobs) - len(todo)} unchanged. {letters} characters, about {cost:.1f} credits at the backup model's price.")
    if cost > ASK_ABOVE and not yes:
        raise SystemExit("That is more than 10 credits. Run again with --yes to go ahead.")
    failed = 0
    with ThreadPoolExecutor(4) as pool:
        for item, problem in zip(todo, pool.map(record, todo)):
            if problem:
                failed += 1
                print(f"  failed: {key(item)}: {problem}")
            else:
                done[key(item)] = item["hash"]
    DONE.parent.mkdir(exist_ok=True)
    DONE.write_text(json.dumps(done, indent=1))
    print(f"Recorded {len(todo) - failed}, failed {failed}.")


def sample_jobs(model: str) -> list[dict]:
    folder, style = ROOT / "samples", main_style()
    text = "हम्म। ठीक है। यह आपने पढ़ा है, या अभी सोचा है?"
    voices = ["mahesh_hi_documentary", "ashok_hi_character", "girish_hi_devotional", "ratan_hi_recovery", "mohit_hi_conversational"]
    jobs = [job(folder, f"{n}-{v.split('_')[0]}-{mood}", text, model, v, style[mood])
            for n, v in enumerate(voices, 1) for mood in MOODS]
    # The same line in both scripts, on the backup model.
    jobs.append(job(folder, "script-devanagari", text, BACKUP_MODEL, voices[0], BACKUP_STYLE["bored"]))
    jobs.append(job(folder, "script-roman", "Hmm. Theek hai. Yeh aapne padha hai, ya abhi socha hai?", BACKUP_MODEL, voices[0], BACKUP_STYLE["bored"]))
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", action="store_true")
    parser.add_argument("--yes", action="store_true", help="allow a run above 10 credits")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    get_client()  # also loads .env
    model = os.environ.get("TTS_MODEL")
    if not model:
        raise SystemExit("TTS_MODEL is missing from .env")
    if args.samples:
        return run(sample_jobs(model), args.yes)
    data = json.loads((ROOT / "app" / "lines.json").read_text(encoding="utf-8"))
    if not data["checked"] or not data["speaker"]:
        raise SystemExit('Read app/lines.json, choose a "speaker", then set "checked" to true.')
    style = main_style()
    jobs = []
    for name, text in all_lines(data).items():
        for mood in MOODS:
            jobs.append(job(AUDIO / "main", f"{name}-{mood}", text, model, data["speaker"], style[mood]))
            jobs.append(job(AUDIO / "backup", f"{name}-{mood}", text, BACKUP_MODEL, data["speaker"], BACKUP_STYLE[mood]))
    run(jobs, args.yes)


if __name__ == "__main__":
    main()
