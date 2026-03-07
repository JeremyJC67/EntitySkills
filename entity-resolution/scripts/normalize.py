#!/usr/bin/env python3
"""
Entity Resolution — Text Normalization
Normalizes names and entity strings for cross-cultural matching.
Pure Python 3.8+ stdlib only.
"""
import re
import unicodedata

# Legal entity suffixes to strip (order matters — longer patterns first)
LEGAL_SUFFIXES = [
    # Full forms first
    r"Public Limited Company",
    r"Private Limited Company",
    r"Limited Liability Company",
    r"Sociedad Anónima",
    r"Société Anonyme",
    r"Aktiengesellschaft",
    r"Gesellschaft mit beschränkter Haftung",
    r"Kabushiki Kaisha",
    r"Kabushiki Gaisha",
    # CJK forms
    r"株式会社",
    r"有限会社",
    r"有限公司",
    r"股份有限公司",
    r"유한회사",
    r"주식회사",
    # Abbreviations
    r"Co\.,?\s*Ltd\.?",
    r"Corp\.?",
    r"Inc\.?",
    r"LLC",
    r"LLP",
    r"Ltd\.?",
    r"Limited",
    r"PLC",
    r"Plc",
    r"S\.?A\.?",
    r"AG",
    r"GmbH",
    r"S\.?L\.?",
    r"S\.?R\.?L\.?",
    r"B\.?V\.?",
    r"N\.?V\.?",
    r"Pty\.?\s*Ltd\.?",
    r"Pte\.?\s*Ltd\.?",
    r"KK",
]

# Build combined pattern: match suffix at end of string, optional trailing punctuation
_SUFFIX_PATTERN = re.compile(
    r"(?:^|[\s,.])\s*(?:" + "|".join(LEGAL_SUFFIXES) + r")\s*[.]?\s*$",
    re.IGNORECASE
)

# Common Unicode transliteration map for characters that NFKD doesn't decompose
_TRANSLIT_MAP = {
    "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE",
    "ø": "o", "Ø": "O", "đ": "d", "Đ": "D", "ł": "l", "Ł": "L",
    "ð": "d", "Ð": "D", "þ": "th", "Þ": "TH",
}


def unicode_normalize(text: str) -> str:
    """NFKD decomposition, strip combining marks (accents)."""
    if not text:
        return text
    # Apply manual transliterations first
    for src, dst in _TRANSLIT_MAP.items():
        text = text.replace(src, dst)
    # NFKD decompose and strip combining characters (accents)
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def case_fold(text: str) -> str:
    """Unicode-aware case folding (handles ß -> ss, etc.)."""
    return text.casefold()


def normalize_whitespace(text: str) -> str:
    """Collapse whitespace, strip non-alphanumeric (keep CJK/Unicode letters)."""
    # Remove punctuation but keep letters (including CJK), digits, spaces
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    # Collapse whitespace
    return re.sub(r"\s+", " ", text).strip()


def normalize_legal_suffix(text: str) -> str:
    """Remove legal entity suffixes (Ltd, GmbH, 株式会社, etc.)."""
    result = _SUFFIX_PATTERN.sub("", text).strip()
    # Remove trailing comma/period left over
    result = re.sub(r"[,.\s]+$", "", result)
    return result if result else text


def transliterate(text: str) -> str:
    """Transliterate to ASCII-friendly form. Preserves CJK characters."""
    # Apply manual map
    for src, dst in _TRANSLIT_MAP.items():
        text = text.replace(src, dst)
    # NFKD + strip combining marks
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def normalize(text: str, entity_type: str = "person") -> str:
    """
    Full normalization pipeline.
    Args:
        text: Raw input string
        entity_type: 'person' or 'company'
    Returns:
        Normalized string ready for similarity comparison
    """
    if not text or not text.strip():
        return ""
    result = text
    # For companies, strip legal suffixes first (before case folding)
    if entity_type == "company":
        result = normalize_legal_suffix(result)
    result = transliterate(result)
    result = case_fold(result)
    result = normalize_whitespace(result)
    return result
