"""Saaras: the student's audio -> text."""
from app.sarvam import call


def transcribe(audio: bytes, mime: str, keyterms: list[str], client, mode: str = "codemix") -> str:
    """codemix writes "index से rows जल्दी मिलती हैं". translit writes everything in Roman letters."""
    mime = mime.split(";")[0] or "audio/webm"  # "audio/webm;codecs=opus" -> "audio/webm"
    result = call(
        client.speech_to_text.transcribe,
        file=("answer." + mime.split("/")[-1], audio, mime),
        model="saaras:v4", mode=mode, keyterms=keyterms[:50],
    )
    return (result.transcript or "").strip()
