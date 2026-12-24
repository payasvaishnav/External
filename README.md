# External

A voice viva for engineering students. You pick the right option, then a tired external examiner asks "Why?"

**You knew the answer. Could you explain it?**

Entry for the Sarvam AI Year-End Hackathon, Learn a New Skill track. **Work in progress:** the judging has not been scored yet.

## Run it

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt    # Linux/Mac: .venv/bin/python
echo SARVAM_API_KEY=your_key > .env
.venv/Scripts/python -m pytest
.venv/Scripts/python -m uvicorn app.main:app --reload          # then open http://localhost:8000
```

The game only uses questions marked `"checked": true` in `app/questions.json`.

## The external's voice

His lines are written and recorded in advance, in three moods: bored, suspicious and grudgingly impressed.
The main set uses Sarvam's latest TTS model. A backup set uses `bulbul:v4-flash`.
