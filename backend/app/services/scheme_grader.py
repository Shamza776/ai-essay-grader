"""Rule-based marking-scheme scorer. No AI involved.

Each criterion can carry:
  - keywords:   terms the teacher expects to see; "a|b" means either is accepted
  - key_points: short statements the answer should make (matched on content words)
If a criterion has neither, the rubric's model answer is split into sentences and
used as shared key points.

The same essay always gets the same score, which makes this a stable reference
to compare the AI against.
"""
import re
from typing import Any, Optional

KEY_POINT_MATCH = 0.6  # share of a key point's content words that must appear

_STOPWORDS = set("""
a about above after again against all am an and any are as at be because been before being below between
both but by can could did do does doing down during each few for from further had has have having he her
here hers herself him himself his how i if in into is it its itself just me more most my myself no nor not
now of off on once only or other our ours ourselves out over own same she should so some such than that
the their theirs them themselves then there these they this those through to too under until up very was
we were what when where which while who whom why will with would you your yours yourself yourselves also
must may might shall
""".split())


def _stem(word: str) -> str:
    for suffix in ("ations", "ation", "ingly", "ings", "ing", "edly", "ies", "es", "ed", "ly", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def _tokens(text: str) -> list[str]:
    return [_stem(w) for w in re.findall(r"[a-z0-9']+", text.lower())]


def _content_words(text: str) -> set[str]:
    return {_stem(w) for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in _STOPWORDS and len(w) > 2}


def _phrase_in(phrase: str, essay_tokens: list[str], essay_token_str: str) -> bool:
    words = _tokens(phrase)
    if not words:
        return False
    if len(words) == 1:
        return words[0] in essay_tokens
    return f" {' '.join(words)} " in essay_token_str


def split_key_points(model_answer: str) -> list[str]:
    parts = re.split(r"(?<=[.!?;])\s+|\n+", model_answer or "")
    return [p.strip(" -•*\t") for p in parts if len(_content_words(p)) >= 2]


def has_scheme(criterion: dict, model_answer: Optional[str]) -> bool:
    return bool(criterion.get("keywords") or criterion.get("key_points") or split_key_points(model_answer or ""))


def score_criterion(essay_text: str, criterion: dict, model_answer: Optional[str] = None) -> Optional[dict]:
    """Score one criterion. Returns None if the criterion has no scheme to apply."""
    max_score = float(criterion["max_score"])
    essay_tokens = _tokens(essay_text)
    essay_token_str = f" {' '.join(essay_tokens)} "
    essay_words = set(essay_tokens)

    keywords = [k for k in (criterion.get("keywords") or []) if str(k).strip()]
    key_points = [p for p in (criterion.get("key_points") or []) if str(p).strip()]
    used_model_answer = False
    if not keywords and not key_points:
        key_points = split_key_points(model_answer or "")
        used_model_answer = True
    if not keywords and not key_points:
        return None

    parts = []
    matched_keywords, missing_keywords = [], []
    for kw in keywords:
        options = [o.strip() for o in str(kw).split("|") if o.strip()]
        (matched_keywords if any(_phrase_in(o, essay_tokens, essay_token_str) for o in options) else missing_keywords).append(kw)
    if keywords:
        parts.append(len(matched_keywords) / len(keywords))

    covered_points, missed_points = [], []
    for point in key_points:
        words = _content_words(point)
        share = len(words & essay_words) / len(words) if words else 0
        (covered_points if share >= KEY_POINT_MATCH else missed_points).append(point)
    if key_points:
        parts.append(len(covered_points) / len(key_points))

    coverage = sum(parts) / len(parts)
    return {
        "criterion": criterion["criterion"],
        "score": round(coverage * max_score, 1),
        "max_score": max_score,
        "coverage": round(coverage, 3),
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "covered_points": covered_points,
        "missed_points": missed_points,
        "used_model_answer": used_model_answer,
    }


def grade_with_scheme(essay_text: str, criteria: list[dict], model_answer: Optional[str] = None) -> dict[str, Any]:
    results = [score_criterion(essay_text, c, model_answer) for c in criteria]
    scored = [r for r in results if r is not None]
    return {
        "criteria": results,
        "total_score": round(sum(r["score"] for r in scored), 1) if scored else None,
        "complete": len(scored) == len(criteria),
    }


def scheme_feedback(result: dict) -> str:
    lines = []
    for r in result["criteria"]:
        if not r:
            continue
        missing = r["missing_keywords"] + r["missed_points"]
        line = f"{r['criterion']}: {r['score']}/{r['max_score']:g}."
        if missing:
            line += " Not found: " + "; ".join(str(m).replace("|", " / ") for m in missing[:4]) + ("…" if len(missing) > 4 else "")
        lines.append(line)
    return "\n".join(lines)
