"""Routes only. The server keeps nothing between requests."""
import json
import time
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.judge import judge
from app.options import find_option
from app.sarvam import SarvamError, get_client
from app.scoring import option_marks, score_explanation, too_short
from app.speech import transcribe

HERE = Path(__file__).parent
app = FastAPI(title="External")


def load_questions() -> dict[str, dict]:
    """Only questions a human has checked are ever used."""
    everything = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    return {q["id"]: q for q in everything if q["checked"]}


@app.middleware("http")
async def limit_size(request: Request, call_next):
    if int(request.headers.get("content-length", 0)) > config.MAX_AUDIO_BYTES:
        return JSONResponse({"error": "too_big"}, 413)
    return await call_next(request)


@app.exception_handler(SarvamError)
def sarvam_failed(request: Request, error: SarvamError):
    return JSONResponse({"error": error.reason}, 503)


def get_question(question_id: str) -> dict:
    question = load_questions().get(question_id)
    if not question:
        raise HTTPException(404, "No such question")
    return question


def hear(question: dict, text: str | None, audio: UploadFile | None, mode: str) -> str:
    if text is not None:
        return text.strip()
    if audio is None:
        raise HTTPException(422, "Send text or audio")
    return transcribe(audio.file.read(), audio.content_type or "", question["keyterms"], get_client(), mode)


@app.get("/api/questions")
def questions():
    return [{k: q[k] for k in ("id", "topic", "question", "options", "why_prompt")} for q in load_questions().values()]


@app.post("/api/option")
def option(question_id: str = Form(), text: str | None = Form(None), audio: UploadFile | None = File(None)):
    question = get_question(question_id)
    heard = hear(question, text, audio, "translit")
    chosen = find_option(heard, question["options"])
    if chosen is None:
        return {"heard": heard, "retry": True}
    return {
        "heard": heard, "retry": False, "chosen": chosen, "correct": chosen == question["answer"],
        "marks": option_marks(chosen, question["answer"]),
        "answer": question["answer"], "answer_text": question["options"][question["answer"]],
    }


@app.post("/api/explain")
def explain(question_id: str = Form(), text: str | None = Form(None), audio: UploadFile | None = File(None)):
    question = get_question(question_id)
    start = time.perf_counter()
    heard = hear(question, text, audio, "codemix")
    after_hearing = time.perf_counter()
    if too_short(heard):
        return {"heard": heard, "retry": True}
    result = score_explanation(question["key_points"], judge(question, heard, get_client()))
    after_judging = time.perf_counter()
    lines = {p["id"]: p for p in question["key_points"]}
    return {
        "heard": heard, "retry": False, "marks": result.marks, "wrong_claim": result.wrong_claim,
        "points": [{"idea": lines[p.id]["idea"], "missing": lines[p.id]["missing"], "marks": p.marks, "earned": p.earned}
                   for p in result.points],
        "seconds": {"hearing": round(after_hearing - start, 2), "judging": round(after_judging - after_hearing, 2)},
    }


@app.get("/")
def home():
    return FileResponse(HERE / "static" / "index.html")


app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
