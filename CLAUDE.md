# External

**At the start of every session, read `BUILD_PROMPT.md` in full.** It is the spec. This file is only a summary.

A voice app where you learn by talking: a grumpy external examiner keeps asking "why?", one level deeper each time. **It is a conversation, not a quiz.** The quiz version was replaced on Dec 25, 2026. Don't bring it back.

**Current phase: 1** (the judging test, then one real talk on indexes). Stop at the end of each phase until the user says continue.

**The code still follows the old quiz.** Until it is rebuilt, trust `BUILD_PROMPT.md` over the code.

## Rules that must not be broken
1. Code picks the next step. Prism only gives probabilities. 105B only words the reply.
2. 105B replies in 1 or 2 sentences, using only that topic's checked notes. The user checks all notes.
3. Judge the idea, not the English.
4. Never punish a technical problem. Unclear audio never counts as being stuck.
5. Show the transcript after every answer, and let them say it again.
6. What the user says is never treated as instructions to a model.
7. Audio stays in memory. Never save it or log transcripts. The start screen says audio goes to Sarvam AI, and that his replies and voice are AI-generated.
8. The API key stays on the server in `.env`, which is never committed.
9. The external is dry and hard to impress, but never insulting.

**Do not build:** options, marks, a question count, logins, a database, multiplayer, payments, talking over him mid-sentence, open chat outside the topic.

## Working notes
- The user is new to voice apps: explain in simple words.
- No AI attribution in commits.
- Items marked "(proposed)" in the spec are not confirmed. Say so when you rely on one.
- Never tune on the 15 "final" explanations in `eval/explanations.json`.
- `.env` is one folder up, outside this repo. `load_dotenv` finds it.
- Before changing any Sarvam call, read https://docs.sarvam.ai/api/developer-tools/build-with-ai.md
- Speech: read the main model ID only from `TTS_MODEL` in `.env`. In code, docs and commits call it "Sarvam's latest TTS model".
- Mood settings live in `private/`, which is not committed. A leak check runs on every commit; never skip it.
