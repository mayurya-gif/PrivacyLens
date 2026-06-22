"""
Vagueness Score engine for PrivacyLens.

Based on the Reidenberg/Bhatia academic taxonomy of vague terms in
privacy policies (Reidenberg et al. 2016; Bhatia et al. 2016).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MODAL_HIGH: set[str] = {"might", "could"}
MODAL_BASE: set[str] = {"may", "would", "likely", "possible", "possibly"}
MODAL_LOW: set[str] = {"can"}

CONDITION_TERMS: set[str] = {
    "appropriate",
    "necessary",
    "needed",
    "applicable",
    "sometimes",
    "depending",
    "reasonably",
    "required",
    "discretion",
    "suitable",
    "warranted",
}
CONDITION_PHRASES: list[str] = [
    "from time to time",
    "as appropriate",
    "as necessary",
    "as needed",
    "as applicable",
    "as required",
    "at our discretion",
    "at our sole discretion",
    "when appropriate",
    "where appropriate",
    "when necessary",
    "as we deem",
    "in our judgment",
    "otherwise reasonably",
]

GENERAL_TERMS: set[str] = {
    "generally",
    "typically",
    "usually",
    "normally",
    "often",
    "primarily",
    "largely",
    "commonly",
    "mostly",
    "widely",
    "regularly",
    "routinely",
    "periodically",
}

QUANTIFIER_TERMS: set[str] = {
    "some",
    "certain",
    "various",
    "many",
    "numerous",
    "few",
    "most",
    "much",
    "several",
    "multiple",
    "different",
    "other",
    "additional",
    "related",
    "relevant",
}
QUANTIFIER_PHRASES: list[str] = [
    "including but not limited to",
    "among other things",
    "and other information",
    "and similar information",
    "and related information",
    "and other purposes",
    "such as",
]

REASSURANCE_PHRASES: list[str] = [
    "we value your privacy",
    "we take your privacy seriously",
    "we are committed to protecting",
    "we care about your privacy",
    "we respect your privacy",
    "best efforts",
    "reasonable efforts",
    "commercially reasonable",
    "industry-standard",
    "industry standard",
    "appropriate security measures",
    "appropriate safeguards",
    "reasonable measures",
    "reasonable steps",
    "privacy is important to us",
    "your privacy matters",
    "we strive to",
    "we endeavor to",
    "we aim to",
]

KNOWN_SERVICES_RE = re.compile(
    r"\b(google analytics|google ads|firebase|facebook|meta pixel|"
    r"mailchimp|stripe|twilio|sendgrid|mixpanel|amplitude|segment|"
    r"appsflyer|adjust|branch|sentry|crashlytics|bugsnag|"
    r"hotjar|intercom|zendesk|salesforce|hubspot)\b",
    re.IGNORECASE,
)

RETENTION_RE = re.compile(
    r"\b(\d+\s*(day|month|year|week|hour)s?|"
    r"immediately|upon\s+request|upon\s+deletion|within\s+\d+)\b",
    re.IGNORECASE,
)

LEGAL_RE = re.compile(
    r"\b(gdpr|ccpa|coppa|pipeda|lgpd|"
    r"art(?:icle)?\.?\s*\d+|§\s*\d+|"
    r"legitimate\s+interest|legal\s+obligation|"
    r"consent|contractual\s+necessity)\b",
    re.IGNORECASE,
)

URL_RE = re.compile(r"https?://[^\s,)\"']+", re.IGNORECASE)

HIGH_STAKES_KEYWORDS: list[str] = [
    "share",
    "sharing",
    "transfer",
    "sell",
    "sale",
    "disclose",
    "disclosure",
    "third part",
    "third-part",
    "partner",
    "vendor",
    "advertis",
    "market",
    "broker",
    "affiliate",
]

PENALTY = {
    "modal_high": 3.0,
    "modal_base": 2.5,
    "modal_low": 1.0,
    "condition": 2.0,
    "condition_phr": 2.5,
    "general": 1.5,
    "quantifier": 1.2,
    "quantifier_phr": 2.0,
    "reassurance": 2.0,
}

BONUS = {
    "named_service": 3.0,
    "retention": 4.0,
    "legal_basis": 3.0,
    "url": 2.0,
}


@dataclass
class SentenceResult:
    text: str
    score: float
    is_high_stakes: bool
    vague_signals: list[tuple[str, str]]
    specificity_signals: list[str]


@dataclass
class VaguenessScore:
    overall_score: float
    grade: str
    grade_letter: str
    modality_density: float
    condition_density: float
    generalization_density: float
    quantifier_density: float
    reassurance_count: int
    specificity_score: float
    flesch_kincaid_grade: float
    word_count: int
    sentence_count: int
    flagged_sentences: list[dict]


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def _score_sentence(sentence: str) -> SentenceResult:
    score = 100.0
    tokens = set(_tokenize(sentence))
    text_lower = sentence.lower()
    signals: list[tuple[str, str]] = []
    positives: list[str] = []

    for w in MODAL_HIGH:
        if w in tokens:
            score -= PENALTY["modal_high"]
            signals.append(("modality_high", w))

    for w in MODAL_BASE:
        if w in tokens:
            score -= PENALTY["modal_base"]
            signals.append(("modality_base", w))

    for w in MODAL_LOW:
        if w in tokens:
            score -= PENALTY["modal_low"]
            signals.append(("modality_low", w))

    matched_condition_words: set[str] = set()
    for phrase in CONDITION_PHRASES:
        if phrase in text_lower:
            score -= PENALTY["condition_phr"]
            signals.append(("condition_phrase", phrase))
            matched_condition_words.update(phrase.split())

    for w in CONDITION_TERMS:
        if w in tokens and w not in matched_condition_words:
            score -= PENALTY["condition"]
            signals.append(("condition_word", w))

    for w in GENERAL_TERMS:
        if w in tokens:
            score -= PENALTY["general"]
            signals.append(("generalization", w))

    matched_quantifier_words: set[str] = set()
    for phrase in QUANTIFIER_PHRASES:
        if phrase in text_lower:
            score -= PENALTY["quantifier_phr"]
            signals.append(("quantifier_phrase", phrase))
            matched_quantifier_words.update(phrase.split())

    for w in QUANTIFIER_TERMS:
        if w in tokens and w not in matched_quantifier_words:
            score -= PENALTY["quantifier"]
            signals.append(("quantifier_word", w))

    for phrase in REASSURANCE_PHRASES:
        if phrase in text_lower:
            score -= PENALTY["reassurance"]
            signals.append(("reassurance", phrase))

    services = KNOWN_SERVICES_RE.findall(sentence)
    unique_services = {s.lower() for s in services}
    for svc in unique_services:
        score += BONUS["named_service"]
        positives.append(f"Named service: {svc}")

    if RETENTION_RE.search(sentence):
        score += BONUS["retention"]
        positives.append("Specific retention period stated")

    if LEGAL_RE.search(sentence):
        score += BONUS["legal_basis"]
        positives.append("Legal basis or regulation cited")

    urls = URL_RE.findall(sentence)
    if urls:
        score += BONUS["url"]
        positives.append(f"Linked resource: {urls[0]}")

    is_high_stakes = any(kw in text_lower for kw in HIGH_STAKES_KEYWORDS)

    return SentenceResult(
        text=sentence,
        score=max(0.0, min(100.0, score)),
        is_high_stakes=is_high_stakes,
        vague_signals=signals,
        specificity_signals=positives,
    )


def _flesch_kincaid_grade(text: str) -> float:
    words = re.findall(r"\b[a-zA-Z]+\b", text)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]

    if not words or not sentences:
        return 0.0

    def syllable_count(word: str) -> int:
        word = word.lower()
        count = len(re.findall(r"[aeiou]+", word))
        if word.endswith("e") and count > 1:
            count -= 1
        return max(1, count)

    total_syllables = sum(syllable_count(w) for w in words)
    asl = len(words) / len(sentences)
    asw = total_syllables / len(words)
    fkgl = 0.39 * asl + 11.8 * asw - 15.59
    return round(max(0.0, fkgl), 1)


def score_policy(policy_text: str) -> VaguenessScore:
    raw_sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", policy_text)
    sentences = [s.strip() for s in raw_sentences if len(s.strip()) > 20]

    if not sentences:
        return VaguenessScore(
            overall_score=0.0,
            grade="extremely_vague",
            grade_letter="F",
            modality_density=0,
            condition_density=0,
            generalization_density=0,
            quantifier_density=0,
            reassurance_count=0,
            specificity_score=0,
            flesch_kincaid_grade=0,
            word_count=0,
            sentence_count=0,
            flagged_sentences=[],
        )

    results: list[SentenceResult] = [_score_sentence(s) for s in sentences]

    total_weight = 0.0
    weighted_sum = 0.0
    for r in results:
        w = 2.0 if r.is_high_stakes else 1.0
        weighted_sum += r.score * w
        total_weight += w

    overall = weighted_sum / total_weight if total_weight else 0.0

    all_words = _tokenize(policy_text)
    word_count = len(all_words)
    words_per_100 = max(word_count / 100, 1)

    def _count_cat(cat_prefix: str) -> int:
        return sum(
            1
            for r in results
            for sig_cat, _ in r.vague_signals
            if sig_cat.startswith(cat_prefix)
        )

    modality_density = _count_cat("modality") / words_per_100
    condition_density = _count_cat("condition") / words_per_100
    general_density = _count_cat("generalization") / words_per_100
    quantifier_density = _count_cat("quantifier") / words_per_100
    reassurance_count = _count_cat("reassurance")

    specificity_signals = sum(len(r.specificity_signals) for r in results)
    specificity_score = min(100.0, specificity_signals * 10.0)

    fk_grade = _flesch_kincaid_grade(policy_text)

    score = round(overall, 1)
    if score >= 80:
        grade, letter = "clear", "A"
    elif score >= 60:
        grade, letter = "mixed", "B"
    elif score >= 40:
        grade, letter = "vague", "C"
    elif score >= 20:
        grade, letter = "very_vague", "D"
    else:
        grade, letter = "extremely_vague", "F"

    sorted_results = sorted(results, key=lambda r: r.score)
    flagged: list[dict] = []
    for r in sorted_results[:5]:
        if r.score < 70:
            flagged.append(
                {
                    "text": r.text,
                    "score": round(r.score, 1),
                    "is_high_stakes": r.is_high_stakes,
                    "vague_signals": r.vague_signals[:6],
                    "specificity_signals": r.specificity_signals,
                }
            )

    return VaguenessScore(
        overall_score=score,
        grade=grade,
        grade_letter=letter,
        modality_density=round(modality_density, 2),
        condition_density=round(condition_density, 2),
        generalization_density=round(general_density, 2),
        quantifier_density=round(quantifier_density, 2),
        reassurance_count=reassurance_count,
        specificity_score=round(specificity_score, 1),
        flesch_kincaid_grade=fk_grade,
        word_count=word_count,
        sentence_count=len(sentences),
        flagged_sentences=flagged,
    )
