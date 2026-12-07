"""Estimated resume-to-job relevance from verified keyword overlap."""

import re

from app.schemas.resume import KeywordAnalysis

_STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "with", "without",
    "from", "by", "at", "as", "is", "are", "be", "been", "being", "this", "that",
    "these", "those", "you", "your", "our", "we", "they", "their", "will", "can",
    "able", "ability", "using", "use", "used", "into", "over", "such", "than",
    "then", "also", "not", "but", "about", "across", "per", "via", "within",
    "including", "include", "includes", "required", "requirements", "requirement",
    "preferred", "responsibilities", "responsibility", "qualifications",
    "qualification", "experience", "experienced", "years", "year", "role", "job",
    "team", "teams", "work", "working", "strong", "plus", "etc", "other", "skills",
    "skill", "looking", "candidate", "candidates", "must", "should", "well",
    "high", "good", "great", "new", "related", "relevant", "environment", "based",
    "knowledge", "understanding", "familiarity", "familiar", "proven", "excellent",
    "opportunity", "position", "company", "who", "what", "when", "where", "how",
    "all", "any", "both", "each", "more", "most", "some", "own", "same", "have",
    "has", "had", "having", "build", "building", "help", "join", "please", "apply",
}


def build_keyword_analysis(
    resume_text: str,
    job_description: str,
    proposed: KeywordAnalysis | None = None,
) -> KeywordAnalysis:
    verified = _verify_proposed(resume_text, job_description, proposed)
    if len(verified.matched_keywords) + len(verified.missing_keywords) >= 6:
        return verified
    return _fallback_keywords(resume_text, job_description)


def compute_match_score(keywords: KeywordAnalysis) -> int:
    matched = len(keywords.matched_keywords)
    missing = len(keywords.missing_keywords)
    total = matched + missing
    if total == 0:
        return 0
    return max(0, min(100, round(100 * matched / total)))


def _verify_proposed(
    resume_text: str,
    job_description: str,
    proposed: KeywordAnalysis | None,
) -> KeywordAnalysis:
    if proposed is None:
        return KeywordAnalysis()

    matched: list[str] = []
    missing: list[str] = []
    for keyword in proposed.matched_keywords + proposed.suggested_keywords:
        if _in_both(keyword, resume_text, job_description):
            _append_unique(matched, keyword)
    for keyword in proposed.missing_keywords + proposed.suggested_keywords:
        if _in_jd_only(keyword, resume_text, job_description):
            _append_unique(missing, keyword)

    # A keyword cannot be both matched and missing.
    missing = [keyword for keyword in missing if keyword.lower() not in {item.lower() for item in matched}]
    suggested = [keyword for keyword in missing if len(keyword) <= 40][:8]
    return KeywordAnalysis(
        matched_keywords=matched[:25],
        missing_keywords=missing[:25],
        suggested_keywords=suggested,
    )


def _fallback_keywords(resume_text: str, job_description: str) -> KeywordAnalysis:
    matched: list[str] = []
    missing: list[str] = []
    for term in _candidate_terms(job_description):
        if _contains(term, resume_text):
            _append_unique(matched, term)
        else:
            _append_unique(missing, term)
    return KeywordAnalysis(
        matched_keywords=matched[:25],
        missing_keywords=missing[:25],
        suggested_keywords=missing[:8],
    )


def _candidate_terms(job_description: str) -> list[str]:
    counts: dict[str, int] = {}
    display: dict[str, str] = {}

    for token in re.findall(r"[A-Za-z][A-Za-z0-9+#./-]{1,}", job_description):
        key = token.lower().strip("./-")
        if key in _STOPWORDS or len(key) < 2:
            continue
        if len(key) < 3 and not token.isupper():
            continue
        counts[key] = counts.get(key, 0) + 1
        display.setdefault(key, token.strip("./-"))

    # Keep short phrases that look like tools, such as "machine learning" or "next.js".
    for phrase in re.findall(r"\b([A-Za-z][A-Za-z0-9+#.]{2,}(?:\s+[A-Za-z][A-Za-z0-9+#.]{2,}){1,2})\b", job_description):
        words = [word for word in phrase.split() if word.lower() not in _STOPWORDS]
        if len(words) < 2:
            continue
        key = " ".join(word.lower() for word in words)
        counts[key] = counts.get(key, 0) + 2
        display.setdefault(key, " ".join(words))

    ranked = sorted(counts, key=lambda item: (-counts[item], item))
    return [display[key] for key in ranked[:30]]


def _in_both(keyword: str, resume_text: str, job_description: str) -> bool:
    text = " ".join(keyword.split()).strip(" ,;/")
    return bool(text) and _contains(text, job_description) and _contains(text, resume_text)


def _in_jd_only(keyword: str, resume_text: str, job_description: str) -> bool:
    text = " ".join(keyword.split()).strip(" ,;/")
    return bool(text) and _contains(text, job_description) and not _contains(text, resume_text)


def _contains(needle: str, haystack: str) -> bool:
    if needle.lower() in haystack.lower():
        return True
    compact_needle = re.sub(r"[^a-z0-9+#]", "", needle.lower())
    compact_haystack = re.sub(r"[^a-z0-9+#]", "", haystack.lower())
    return len(compact_needle) >= 3 and compact_needle in compact_haystack


def _append_unique(items: list[str], value: str) -> None:
    if any(existing.lower() == value.lower() for existing in items):
        return
    items.append(value)
