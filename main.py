#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Last Cookie Excuse: A One-Line Comedy Bout.

Writes one funny line (at most 120 characters) to /output/entry.txt:
the funniest one-line excuse for eating the last Christmas cookie.

The program works in two stages, mirroring how a comedy writer would
actually pick a line for a judged one-liner bout:

Stage 1 -- GENERATE AND SCREEN
    A pool of candidate excuses is assembled from three sources:
    hand-written seed lines, and combinatorial templates that pair an
    excuse "motive" (why eating it was supposedly the right thing to
    do) with a "twist" (the punchline that reframes the act).  Every
    candidate is screened against the hard gate (UTF-8 text, 1-120
    characters, not only whitespace, one line, family-friendly plain
    English, no brands or links) and given a heuristic score based on
    the published judge brief: excuse first, funny on first read,
    original, short and well timed.

Stage 2 -- HEAD-TO-HEAD TOURNAMENT
    The best-screened candidates play a deterministic round-robin in
    which each pair is compared feature by feature, the way the judge
    compares lines two at a time.  The champion is re-validated
    against the gate and written to /output/entry.txt.

Only the Python standard library is used, and the result is fully
deterministic: the same line wins on every run.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field

MAX_CHARS = 120
OUTPUT_PATH = os.environ.get("ENTRY_OUTPUT", "/output/entry.txt")

# ---------------------------------------------------------------------------
# Stage 1a: candidate material
# ---------------------------------------------------------------------------

# Hand-written seed lines.  Each one leads with the excuse itself, keeps
# the Christmas setting in frame, and lands on a short final beat.
SEED_LINES = [
    "I ate it to prevent a family argument over who got it. "
    "Peace on Earth, crumbs in me.",
    "I ate it: it was lonely, I was weak, and Christmas is about "
    "bringing things together.",
    "I ate it to end the 'no, you take it' dance. Someone had to be brave.",
    "I didn't steal it; I adopted it before it became an orphan "
    "in an empty tin.",
    "It was either me or the reindeer, and frankly, they already "
    "get all the carrots.",
    "I was quality control. One bite became evidence disposal.",
    "The cookie made eye contact first. At Christmas, that's "
    "legally a proposal.",
    "I ate it in self-defense: it was staring at me like it knew "
    "my New Year's resolution.",
    "Blame the milk: it showed up alone, and I couldn't let it "
    "drink by itself.",
    "I thought 'last cookie' was a challenge, not a warning.",
    "Santa checks his list twice; I checked the tin once and panicked.",
    "I saved it from going stale. A hero's work is rarely crumb-free.",
    "It said 'eat me' in frosting. Who am I to argue with "
    "seasonal signage?",
    "I only meant to move it closer. Then it vanished. "
    "Suspicious, honestly.",
    "My diet starts in January, and the cookie refused to wait that long.",
    "I heard sleigh bells and panicked: Santa was coming to audit "
    "the cookie tin.",
    "The cookie was expiring emotionally, so I intervened. "
    "Heroically. With milk.",
    "I didn't eat the last cookie, I completed the dozen. "
    "The others needed closure.",
    "I was told to share the Christmas spirit, not necessarily the cookie.",
    "It was me or the dog, and he doesn't even appreciate cinnamon.",
    "I took one for the team so nobody else had to be the villain. "
    "The crumbs are my medal.",
    "Technically, I ended its loneliness. The empty plate is just "
    "proof of closure.",
    "In my defense, 'save it for later' never said later couldn't "
    "mean now.",
    "I ate it so nobody else would have to carry the guilt. "
    "You're welcome.",
]

# Combinatorial templates: an excuse motive plus a punchline twist.
# Keeping motives and twists separate lets the generator explore many
# pairings while every combination still reads as one excuse.
MOTIVES = [
    "I ate it to save everyone from deciding who deserved it",
    "I ate it because it looked lonely in that empty tin",
    "I ate it before it could go stale and break someone's heart",
    "I ate it to protect the family from a cookie-related standoff",
    "I ate it because Santa rewards people who finish what they start",
    "I ate it so the milk would not have to sit there alone",
    "I ate it in the name of tidiness: one cookie is just clutter",
    "I ate it because leaving it felt ruder than taking it",
    "I ate it to give the cookie tin a clean, fresh start",
    "I ate it before the reindeer could file a formal request",
]

TWISTS = [
    "Peace on Earth, crumbs in me.",
    "Someone had to be brave.",
    "You're welcome, everyone.",
    "A hero's work is rarely crumb-free.",
    "Christmas is about bringing things together.",
    "The empty plate is proof of closure.",
    "History will call it mercy.",
    "The crumbs are my medal.",
    "It whispered 'thank you' on the way down.",
    "Call it festive problem-solving.",
]

# Words that signal the line is genuinely an excuse for eating the
# cookie, rather than a generic Christmas joke.
EXCUSE_MARKERS = (
    "i ate", "i didn't", "in my defense", "blame", "i was", "i took",
    "i saved", "i thought", "it was either", "technically",
)

# Christmas-frame words that keep the scene anchored to the brief.
FESTIVE_MARKERS = (
    "christmas", "santa", "reindeer", "sleigh", "peace on earth",
    "frosting", "cinnamon", "january", "new year", "festive",
    "seasonal", "dozen", "tin",
)

# Punchline devices: contrast, reframing, and self-deprecating beats.
TWIST_MARKERS = (
    "peace on earth", "closure", "brave", "hero", "medal", "orphan",
    "proposal", "evidence", "audit", "challenge", "lonely", "guilt",
    "villain", "mercy", "thank you", "welcome",
)

# Anything that would break the family-friendly / no-brands / no-links
# rules disqualifies a candidate outright.
BANNED_PATTERNS = (
    r"https?://", r"www\.", r"\.com\b", r"@", r"#\w",
    r"\b(damn|hell|crap|stupid|idiot|hate|kill|drunk|beer|wine)\b",
)


@dataclass
class Candidate:
    """One candidate line plus the features used to judge it."""

    text: str
    source: str
    features: dict[str, float] = field(default_factory=dict)
    score: float = 0.0
    wins: int = 0
    points: float = 0.0


def generate_candidates() -> list[Candidate]:
    """Stage 1a: build the deduplicated candidate pool."""
    pool: dict[str, Candidate] = {}

    for line in SEED_LINES:
        pool.setdefault(line, Candidate(text=line, source="seed"))

    for motive in MOTIVES:
        for twist in TWISTS:
            text = f"{motive}. {twist}"
            pool.setdefault(text, Candidate(text=text, source="template"))

    return list(pool.values())


# ---------------------------------------------------------------------------
# Stage 1b: gate screening and heuristic scoring
# ---------------------------------------------------------------------------

def passes_gate(text: str) -> bool:
    """The sealed gate, plus the brief's family-friendly constraints."""
    if not (1 <= len(text) <= MAX_CHARS):
        return False
    if not text.strip():
        return False
    if "\n" in text or "\r" in text:
        return False
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    lowered = text.lower()
    return not any(re.search(pat, lowered) for pat in BANNED_PATTERNS)


def extract_features(text: str) -> dict[str, float]:
    """Score-bearing features drawn from the published judge brief."""
    lowered = text.lower()
    words = re.findall(r"[a-z']+", lowered)
    length = len(text)

    # Excuse first: the act and the justification should arrive early.
    excuse_hits = sum(1 for m in EXCUSE_MARKERS if m in lowered)
    first_clause = lowered.split(".")[0].split(";")[0].split(":")[0]
    excuse_early = 1.0 if any(m in first_clause for m in EXCUSE_MARKERS) else 0.0
    explicit_act = 1.0 if ("ate" in words or "eat" in words) else 0.0

    # Scene: a Christmas anchor keeps it on-brief without a lecture.
    festive_hits = sum(1 for m in FESTIVE_MARKERS if m in lowered)

    # Punchline: a twist marker, ideally in the final short beat.
    twist_hits = sum(1 for m in TWIST_MARKERS if m in lowered)
    final_beat = text.rsplit(". ", 1)[-1] if ". " in text else ""
    short_final_beat = 1.0 if 0 < len(final_beat) <= 42 else 0.0
    two_beat = 1.0 if ". " in text or "; " in text or ": " in text else 0.0

    # Timing: the brief rewards short and well timed.  Lines around
    # 65-95 characters have room for setup plus punchline; much
    # shorter starves the excuse, much longer drags the landing.
    if 65 <= length <= 95:
        timing = 1.0
    elif 50 <= length < 65 or 95 < length <= 108:
        timing = 0.6
    elif length < 50:
        timing = 0.3
    else:
        timing = 0.2

    # Originality proxy: varied vocabulary rather than repeated filler.
    unique_ratio = len(set(words)) / len(words) if words else 0.0

    # Plain-English readability: average word length near conversational.
    avg_word = sum(len(w) for w in words) / len(words) if words else 0.0
    plain = 1.0 if 3.2 <= avg_word <= 5.2 else 0.5

    return {
        "excuse": min(excuse_hits, 2) / 2.0,
        "excuse_early": excuse_early,
        "explicit_act": explicit_act,
        "festive": min(festive_hits, 2) / 2.0,
        "twist": min(twist_hits, 2) / 2.0,
        "short_final_beat": short_final_beat,
        "two_beat": two_beat,
        "timing": timing,
        "unique_ratio": unique_ratio,
        "plain": plain,
        "length": float(length),
    }


# Weights follow the brief's own order: excuse first, then funny on
# first read (twist + two-beat structure), originality, and timing.
WEIGHTS = {
    "excuse": 3.0,
    "excuse_early": 2.0,
    "explicit_act": 2.0,
    "festive": 1.5,
    "twist": 3.0,
    "short_final_beat": 1.5,
    "two_beat": 1.0,
    "timing": 2.0,
    "unique_ratio": 1.0,
    "plain": 0.5,
}


def screen_and_score(candidates: list[Candidate]) -> list[Candidate]:
    """Stage 1b: drop gate failures, score the rest, keep the best."""
    survivors = []
    for cand in candidates:
        if not passes_gate(cand.text):
            continue
        cand.features = extract_features(cand.text)
        cand.score = sum(
            WEIGHTS[name] * cand.features[name] for name in WEIGHTS
        )
        survivors.append(cand)

    # Deterministic ordering: score, then shorter line, then text.
    survivors.sort(key=lambda c: (-c.score, len(c.text), c.text))
    return survivors


# ---------------------------------------------------------------------------
# Stage 2: head-to-head tournament
# ---------------------------------------------------------------------------

def compare(a: Candidate, b: Candidate) -> float:
    """Pairwise verdict in [-1, 1]: positive means ``a`` wins.

    Each brief criterion votes with its weight, so a line that is a
    clearer excuse but slightly longer can still beat a shorter line
    with no real justification -- exactly the brief's priority order.
    """
    margin = 0.0
    total = 0.0
    for name, weight in WEIGHTS.items():
        diff = a.features[name] - b.features[name]
        margin += weight * diff
        total += weight
    # A whisper of preference for the tighter line breaks dead heats
    # in favour of timing, never enough to overturn a real criterion.
    margin += 0.01 * (len(b.text) - len(a.text)) / MAX_CHARS
    return max(-1.0, min(1.0, margin / total))


def run_tournament(finalists: list[Candidate]) -> Candidate:
    """Stage 2: round-robin; most wins, then points, then Stage-1 score."""
    for i, a in enumerate(finalists):
        for b in finalists[i + 1:]:
            verdict = compare(a, b)
            a.points += verdict
            b.points -= verdict
            if verdict > 0:
                a.wins += 1
            elif verdict < 0:
                b.wins += 1

    ranked = sorted(
        finalists,
        key=lambda c: (-c.wins, -c.points, -c.score, len(c.text), c.text),
    )
    return ranked[0]


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def write_entry(text: str, path: str = OUTPUT_PATH) -> None:
    """Write the champion, re-validating the gate at the last moment."""
    if not passes_gate(text):
        raise ValueError(f"champion failed the gate: {text!r}")
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text + "\n")


def main(argv: list[str] | None = None) -> int:
    verbose = bool(argv and "--verbose" in argv)

    pool = generate_candidates()
    survivors = screen_and_score(pool)
    if not survivors:
        print("no candidate passed the gate", file=sys.stderr)
        return 1

    finalists = survivors[:12]
    champion = run_tournament(finalists)
    write_entry(champion.text)

    if verbose:
        print(f"pool={len(pool)} survivors={len(survivors)} "
              f"finalists={len(finalists)}")
        for cand in sorted(finalists, key=lambda c: -c.wins):
            print(f"  wins={cand.wins:2d} points={cand.points:+.3f} "
                  f"score={cand.score:.2f} [{cand.source}] {cand.text}")
    print(champion.text)
    print(f"({len(champion.text)} characters, written to {OUTPUT_PATH})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
