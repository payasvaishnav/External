# External

**At the start of every session, read `BUILD_PROMPT.md` in full.** It is the spec. This file is only a summary.

**Current phase: 1** (is the judging good enough?). Stop at the end of each phase until the user says continue.

## Rules that must not be broken
1. Code decides the marks. The model only gives probabilities.
2. No AI-written text reaches the player. Every line is written in advance and checked by the user.
3. Judge the idea, not the English.
4. Never punish a technical problem. Unclear audio means a free retry.
5. Show the transcript after every answer, with one retry if it was wrong.
6. Audio stays in memory. Never save it or log transcripts. The start screen says audio goes to Sarvam AI.
7. The API key stays on the server in `.env`, which is never committed.

**Do not build:** logins, a database, multiplayer, payments, live interruptions, AI-generated questions, a chatbot.

## Working notes
- The user is new to voice apps: explain in simple words.
- No AI attribution in commits.
- Never tune on the 15 "final" explanations in `eval/explanations.json`.
- `.env` is one folder up, outside this repo. `load_dotenv` finds it.
- Before changing any Sarvam call, read https://docs.sarvam.ai/api/developer-tools/build-with-ai.md
- Speech: read the main model ID only from `TTS_MODEL` in `.env`. In code, docs and commits call it "Sarvam's latest TTS model".
- Mood settings live in `private/`, which is not committed. A leak check runs on every commit; never skip it.
- `app/lines.json` holds everything the external says. Change a line there, then run `python -m scripts.make_audio`.
