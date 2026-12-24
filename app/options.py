"""Spoken answer -> A, B, C, D or None. Plain code, no model.

None means "I'm not sure what you said", and the student gets a free retry.
"""
import re
from difflib import SequenceMatcher

# How each letter tends to be written down when someone says it.
LETTERS = {
    "A": {"a", "ए", "ay"},
    "B": {"b", "बी", "bee", "be"},
    "C": {"c", "सी", "see", "si"},
    "D": {"d", "डी", "dee", "di"},
}
OPTION_WORDS = {"option", "ऑप्शन", "opshan", "opsan"}
FILLER = {
    "answer", "is", "the", "it", "its", "sir", "mera", "hai", "jawab", "uttar", "hoga", "wala", "i", "think", "um", "uh",
    "sahi", "correct", "my", "ji", "toh", "to", "मेरा", "है", "जवाब", "होगा", "वाला", "सर", "आंसर", "सही",
}

# Words found in most options, so they say nothing about which one was meant.
COMMON = {"hai", "hain", "ho", "hota", "hote", "hoti", "jata", "jaata", "jate", "jaate", "jati", "jaati", "par", "aam", "taur",
          "aur", "ya", "mein", "ka", "ki", "ke", "hi"}
NO = {"nahi", "nahin", "nhi", "not", "no"}


def _words(text: str) -> list[str]:
    # \w misses Hindi vowel signs, so keep the whole Devanagari block as well.
    return re.findall(r"[\w\u0900-\u097F]+", text.lower().replace("।", " "))


def _letter(word: str) -> str | None:
    return next((letter for letter, forms in LETTERS.items() if word in forms), None)


def _match(option: str, said: list[str]) -> float:
    """How well the two match, from 0 to 1. Extra words and missing words both cost."""
    wanted = [w for w in _words(option) if w not in COMMON]
    said = [w for w in said if w not in COMMON | FILLER]
    if any(w in NO for w in said) and not any(w in NO for w in wanted):
        return 0.0  # "sasta nahi" must not count as "sasta"
    hits = sum(any(SequenceMatcher(None, w, s).ratio() >= 0.8 for s in said) for w in wanted)
    return 2 * hits / (len(wanted) + len(said)) if said else 0.0


def find_option(text: str, options: dict[str, str]) -> str | None:
    words = _words(text)

    # 1. "option B"
    named = {_letter(after) for word, after in zip(words, words[1:]) if word in OPTION_WORDS} - {None}
    if named:
        return named.pop() if len(named) == 1 else None

    # 2. Just the letter, perhaps with filler: "sir, B hai"
    rest = [w for w in words if w not in FILLER | OPTION_WORDS]
    letters = {_letter(w) for w in rest}
    if rest and None not in letters:
        return letters.pop() if len(letters) == 1 else None

    # 3. The option itself. It must be a clear winner.
    ranked = sorted(((_match(o, words), key) for key, o in options.items()), reverse=True)
    if ranked[0][0] >= 0.6 and ranked[0][0] - ranked[1][0] >= 0.2:
        return ranked[0][1]
    return None
