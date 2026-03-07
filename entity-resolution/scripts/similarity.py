#!/usr/bin/env python3
"""
Entity Resolution — Similarity Scoring
Similarity algorithms for entity matching. Pure Python 3.8+ stdlib only.
"""


def jaro_winkler(s1: str, s2: str, winkler_prefix_weight: float = 0.1) -> float:
    """Jaro-Winkler similarity between two strings. Returns float [0, 1]."""
    if s1 == s2:
        return 1.0
    if not s1 or not s2:
        return 0.0

    len1, len2 = len(s1), len(s2)
    match_distance = max(len1, len2) // 2 - 1
    if match_distance < 0:
        match_distance = 0

    s1_matches = [False] * len1
    s2_matches = [False] * len2
    matches = 0
    transpositions = 0

    for i in range(len1):
        start = max(0, i - match_distance)
        end = min(i + match_distance + 1, len2)
        for j in range(start, end):
            if s2_matches[j] or s1[i] != s2[j]:
                continue
            s1_matches[i] = True
            s2_matches[j] = True
            matches += 1
            break

    if matches == 0:
        return 0.0

    k = 0
    for i in range(len1):
        if not s1_matches[i]:
            continue
        while not s2_matches[k]:
            k += 1
        if s1[i] != s2[k]:
            transpositions += 1
        k += 1

    jaro = (matches / len1 + matches / len2 +
            (matches - transpositions / 2) / matches) / 3

    # Winkler modification: boost for common prefix (up to 4 chars)
    prefix = 0
    for i in range(min(4, len1, len2)):
        if s1[i] == s2[i]:
            prefix += 1
        else:
            break

    return jaro + prefix * winkler_prefix_weight * (1 - jaro)


def levenshtein_ratio(s1: str, s2: str) -> float:
    """Normalized Levenshtein similarity [0, 1]. Uses stdlib difflib."""
    if s1 == s2:
        return 1.0
    if not s1 or not s2:
        return 0.0
    from difflib import SequenceMatcher
    return SequenceMatcher(None, s1, s2).ratio()


def token_similarity(s1: str, s2: str) -> float:
    """Jaccard similarity on token sets. Order-independent."""
    if s1 == s2:
        return 1.0
    tokens1 = set(s1.lower().split())
    tokens2 = set(s2.lower().split())
    if not tokens1 and not tokens2:
        return 1.0
    if not tokens1 or not tokens2:
        return 0.0
    intersection = tokens1 & tokens2
    union = tokens1 | tokens2
    return len(intersection) / len(union)


def soundex(name: str) -> str:
    """American Soundex encoding."""
    if not name:
        return ""
    name = name.upper()
    # Keep only alpha
    name = "".join(c for c in name if c.isalpha())
    if not name:
        return ""

    codes = {
        "B": "1", "F": "1", "P": "1", "V": "1",
        "C": "2", "G": "2", "J": "2", "K": "2", "Q": "2",
        "S": "2", "X": "2", "Z": "2",
        "D": "3", "T": "3",
        "L": "4",
        "M": "5", "N": "5",
        "R": "6",
    }

    result = name[0]
    prev_code = codes.get(name[0], "0")

    for char in name[1:]:
        code = codes.get(char, "0")
        if code != "0" and code != prev_code:
            result += code
        prev_code = code if code != "0" else prev_code

    # Pad with zeros or truncate to 4 characters
    return (result + "000")[:4]


def phonetic_match(s1: str, s2: str) -> float:
    """Compare Soundex codes. Returns 1.0 if match, 0.0 otherwise."""
    if not s1 or not s2:
        return 0.0
    # Compare first token only (primary name)
    t1 = s1.split()[0] if s1.split() else s1
    t2 = s2.split()[0] if s2.split() else s2
    code1 = soundex(t1)
    code2 = soundex(t2)
    if not code1 or not code2:
        return 0.0
    return 1.0 if code1 == code2 else 0.0


def composite_score(
    s1: str,
    s2: str,
    weights: dict = None
) -> float:
    """
    Weighted composite similarity score.
    Default weights: jaro_winkler=0.35, levenshtein=0.25,
                     token=0.25, phonetic=0.15
    Returns float [0, 1].
    """
    if weights is None:
        weights = {
            "jaro_winkler": 0.35,
            "levenshtein": 0.25,
            "token": 0.25,
            "phonetic": 0.15,
        }
    scores = {
        "jaro_winkler": jaro_winkler(s1, s2),
        "levenshtein": levenshtein_ratio(s1, s2),
        "token": token_similarity(s1, s2),
        "phonetic": phonetic_match(s1, s2),
    }
    total = sum(scores[k] * weights.get(k, 0) for k in scores)
    return round(total, 4)
