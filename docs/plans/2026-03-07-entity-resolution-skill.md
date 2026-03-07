# Entity Resolution Skill Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a standalone Claude Code skill that makes Claude a multilingual entity resolution expert — matching and deduplicating records across languages and cultures.

**Architecture:** Standalone skill at `entity-resolution/` with progressive disclosure: lean SKILL.md (~300 lines) routes to 3 reference files and 3 Python scripts. Scripts use only Python 3.8+ stdlib (zero external dependencies).

**Tech Stack:** Python 3.8+ stdlib (`unicodedata`, `difflib`, `csv`, `json`, `re`, `argparse`), Markdown, pytest for testing.

**Skill root:** `/home/jicwang/EntitySkills/entity-resolution/`

---

### Task 1: scripts/normalize.py — Core Normalization

**Files:**
- Create: `entity-resolution/scripts/normalize.py`
- Create: `entity-resolution/scripts/test_normalize.py`

**Step 1: Write the failing tests**

```python
#!/usr/bin/env python3
"""Tests for normalize.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from normalize import (
    unicode_normalize, case_fold, normalize_whitespace,
    normalize_legal_suffix, transliterate, normalize
)

def test_unicode_normalize_accents():
    assert unicode_normalize("café") == "cafe"
    assert unicode_normalize("naïve") == "naive"

def test_unicode_normalize_passthrough():
    assert unicode_normalize("hello") == "hello"

def test_case_fold():
    assert case_fold("HELLO World") == "hello world"
    assert case_fold("GROßE") == "grosse"

def test_normalize_whitespace():
    assert normalize_whitespace("  hello   world  ") == "hello world"
    assert normalize_whitespace("hello,  world!") == "hello world"

def test_normalize_legal_suffix_ltd():
    assert normalize_legal_suffix("HSBC Holdings Ltd") == "HSBC Holdings"
    assert normalize_legal_suffix("HSBC Holdings Limited") == "HSBC Holdings"
    assert normalize_legal_suffix("HSBC Holdings Co., Ltd.") == "HSBC Holdings"

def test_normalize_legal_suffix_gmbh():
    assert normalize_legal_suffix("Siemens AG") == "Siemens"
    assert normalize_legal_suffix("Bosch GmbH") == "Bosch"

def test_normalize_legal_suffix_plc():
    assert normalize_legal_suffix("Barclays PLC") == "Barclays"
    assert normalize_legal_suffix("Barclays Public Limited Company") == "Barclays"

def test_normalize_legal_suffix_asian():
    assert normalize_legal_suffix("Toyota 株式会社") == "Toyota"
    assert normalize_legal_suffix("Samsung 유한회사") == "Samsung"

def test_normalize_legal_suffix_no_suffix():
    assert normalize_legal_suffix("John Smith") == "John Smith"

def test_transliterate_ascii():
    assert transliterate("hello") == "hello"

def test_transliterate_latin_extended():
    assert transliterate("José García") == "Jose Garcia"
    assert transliterate("Müller") == "Muller"

def test_normalize_person():
    result = normalize("  José  GARCÍA  López  ", entity_type="person")
    assert result == "jose garcia lopez"

def test_normalize_company():
    result = normalize("HSBC Holdings Public Limited Company", entity_type="company")
    assert result == "hsbc holdings"

def test_normalize_empty():
    assert normalize("") == ""
    assert normalize("   ") == ""

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
```

**Step 2: Run tests to verify they fail**

Run: `cd /home/jicwang/EntitySkills && python3 -m pytest entity-resolution/scripts/test_normalize.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'normalize'`

**Step 3: Write minimal implementation**

```python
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
    r"\s*[,.]?\s*(?:" + "|".join(LEGAL_SUFFIXES) + r")\s*[.]?\s*$",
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
```

**Step 4: Run tests to verify they pass**

Run: `cd /home/jicwang/EntitySkills && python3 -m pytest entity-resolution/scripts/test_normalize.py -v`
Expected: ALL PASS

**Step 5: Commit**

```bash
git add entity-resolution/scripts/normalize.py entity-resolution/scripts/test_normalize.py
git commit -m "feat: add normalize.py with tests — Unicode, legal suffix, transliteration"
```

---

### Task 2: scripts/similarity.py — Similarity Scoring

**Files:**
- Create: `entity-resolution/scripts/similarity.py`
- Create: `entity-resolution/scripts/test_similarity.py`

**Step 1: Write the failing tests**

```python
#!/usr/bin/env python3
"""Tests for similarity.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from similarity import (
    jaro_winkler, levenshtein_ratio, token_similarity,
    soundex, phonetic_match, composite_score
)

# --- Jaro-Winkler ---
def test_jaro_winkler_identical():
    assert jaro_winkler("hello", "hello") == 1.0

def test_jaro_winkler_empty():
    assert jaro_winkler("", "") == 1.0
    assert jaro_winkler("hello", "") == 0.0

def test_jaro_winkler_similar():
    score = jaro_winkler("martha", "marhta")
    assert 0.95 < score <= 1.0

def test_jaro_winkler_different():
    score = jaro_winkler("hello", "world")
    assert score < 0.5

# --- Levenshtein ---
def test_levenshtein_identical():
    assert levenshtein_ratio("hello", "hello") == 1.0

def test_levenshtein_empty():
    assert levenshtein_ratio("", "") == 1.0
    assert levenshtein_ratio("hello", "") == 0.0

def test_levenshtein_one_edit():
    score = levenshtein_ratio("kitten", "sitten")
    assert 0.8 < score < 1.0

# --- Token similarity ---
def test_token_similarity_identical():
    assert token_similarity("john smith", "john smith") == 1.0

def test_token_similarity_reordered():
    assert token_similarity("john smith", "smith john") == 1.0

def test_token_similarity_partial():
    score = token_similarity("john smith jr", "john smith")
    assert 0.5 < score < 1.0

def test_token_similarity_empty():
    assert token_similarity("", "") == 1.0

# --- Soundex ---
def test_soundex_basic():
    assert soundex("Robert") == "R163"
    assert soundex("Rupert") == "R163"

def test_soundex_short():
    assert soundex("A") == "A000"

def test_soundex_empty():
    assert soundex("") == ""

# --- Phonetic match ---
def test_phonetic_match_similar():
    assert phonetic_match("Robert", "Rupert") == 1.0

def test_phonetic_match_different():
    assert phonetic_match("Robert", "Smith") == 0.0

# --- Composite ---
def test_composite_identical():
    score = composite_score("john smith", "john smith")
    assert score == 1.0

def test_composite_similar():
    score = composite_score("muhammad ali", "mohamed ali")
    assert score > 0.7

def test_composite_different():
    score = composite_score("john smith", "jane doe")
    assert score < 0.5

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
```

**Step 2: Run tests to verify they fail**

Run: `cd /home/jicwang/EntitySkills && python3 -m pytest entity-resolution/scripts/test_similarity.py -v`
Expected: FAIL — `ModuleNotFoundError`

**Step 3: Write minimal implementation**

```python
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
```

**Step 4: Run tests to verify they pass**

Run: `cd /home/jicwang/EntitySkills && python3 -m pytest entity-resolution/scripts/test_similarity.py -v`
Expected: ALL PASS

**Step 5: Commit**

```bash
git add entity-resolution/scripts/similarity.py entity-resolution/scripts/test_similarity.py
git commit -m "feat: add similarity.py with tests — Jaro-Winkler, Levenshtein, Soundex, composite"
```

---

### Task 3: scripts/resolve.py — Resolution Pipeline

**Files:**
- Create: `entity-resolution/scripts/resolve.py`
- Create: `entity-resolution/scripts/test_resolve.py`
- Create: `entity-resolution/scripts/test_data/` (test fixtures)

**Step 1: Write the failing tests**

```python
#!/usr/bin/env python3
"""Tests for resolve.py"""
import sys, os, json, csv, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from resolve import (
    load_records, build_blocking_keys, classify, resolve
)

def _write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def _write_json(path, records):
    with open(path, "w") as f:
        json.dump(records, f)


def test_load_records_csv():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        w = csv.DictWriter(f, fieldnames=["id", "name"])
        w.writeheader()
        w.writerow({"id": "1", "name": "John Smith"})
        path = f.name
    records = load_records(path)
    assert len(records) == 1
    assert records[0]["name"] == "John Smith"
    os.unlink(path)

def test_load_records_json():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump([{"id": "1", "name": "John Smith"}], f)
        path = f.name
    records = load_records(path)
    assert len(records) == 1
    assert records[0]["name"] == "John Smith"
    os.unlink(path)

def test_build_blocking_keys():
    records = [
        {"name": "John Smith"},
        {"name": "Jane Doe"},
        {"name": "John Snow"},
    ]
    blocks = build_blocking_keys(records, field="name", method="first3")
    assert "joh" in blocks
    assert len(blocks["joh"]) == 2  # John Smith and John Snow

def test_classify_match():
    assert classify(0.90, t_high=0.85, t_low=0.60) == "MATCH"

def test_classify_review():
    assert classify(0.70, t_high=0.85, t_low=0.60) == "REVIEW"

def test_classify_no_match():
    assert classify(0.50, t_high=0.85, t_low=0.60) == "NO_MATCH"

def test_resolve_end_to_end():
    with tempfile.TemporaryDirectory() as tmpdir:
        a_path = os.path.join(tmpdir, "a.csv")
        b_path = os.path.join(tmpdir, "b.csv")
        out_path = os.path.join(tmpdir, "results.json")

        _write_csv(a_path, [
            {"id": "a1", "name": "Muhammad Ali"},
            {"id": "a2", "name": "John Smith"},
        ])
        _write_csv(b_path, [
            {"id": "b1", "name": "Mohamed Ali"},
            {"id": "b2", "name": "Jane Doe"},
        ])
        results = resolve(
            a_path, b_path,
            name_field="name",
            t_high=0.85, t_low=0.40,
            output_path=out_path
        )
        # Muhammad/Mohamed should score high
        ali_results = [r for r in results if "ali" in r["name_a"].lower()]
        assert len(ali_results) > 0
        assert ali_results[0]["decision"] in ("MATCH", "REVIEW")
        # Output file should exist
        assert os.path.exists(out_path)

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
```

**Step 2: Run tests to verify they fail**

Run: `cd /home/jicwang/EntitySkills && python3 -m pytest entity-resolution/scripts/test_resolve.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
#!/usr/bin/env python3
"""
Entity Resolution — Resolution Pipeline
End-to-end record matching pipeline. Pure Python 3.8+ stdlib only.
"""
import csv
import json
import argparse
import os
import sys
from collections import defaultdict

# Import sibling modules
sys.path.insert(0, os.path.dirname(__file__))
from normalize import normalize
from similarity import composite_score


def load_records(path: str) -> list:
    """Load records from CSV or JSON file."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    elif ext == ".csv":
        with open(path, "r", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    else:
        raise ValueError(f"Unsupported file format: {ext}. Use .csv or .json")


def build_blocking_keys(
    records: list, field: str = "name", method: str = "first3"
) -> dict:
    """
    Group records by blocking key to avoid O(n^2) comparisons.
    Methods: 'first3' (first 3 chars of normalized name)
    Returns: dict mapping blocking_key -> list of (index, record)
    """
    blocks = defaultdict(list)
    for i, record in enumerate(records):
        value = record.get(field, "")
        normalized = normalize(value, entity_type="person").lower()
        if method == "first3":
            key = normalized[:3] if len(normalized) >= 3 else normalized
        else:
            key = normalized[:3] if len(normalized) >= 3 else normalized
        if key:
            blocks[key].append((i, record))
    return dict(blocks)


def classify(score: float, t_high: float = 0.85, t_low: float = 0.60) -> str:
    """Classify a similarity score into MATCH/REVIEW/NO_MATCH."""
    if score >= t_high:
        return "MATCH"
    elif score <= t_low:
        return "NO_MATCH"
    else:
        return "REVIEW"


def resolve(
    file_a: str,
    file_b: str,
    name_field: str = "name",
    entity_type: str = "person",
    t_high: float = 0.85,
    t_low: float = 0.60,
    output_path: str = None,
) -> list:
    """
    Full entity resolution pipeline.
    1. Load records from both files
    2. Normalize name fields
    3. Block by first-3-chars
    4. Score all candidate pairs within blocks
    5. Classify each pair
    6. Output results
    """
    records_a = load_records(file_a)
    records_b = load_records(file_b)

    # Build blocking keys for both sets
    blocks_a = build_blocking_keys(records_a, field=name_field, method="first3")
    blocks_b = build_blocking_keys(records_b, field=name_field, method="first3")

    results = []
    seen_pairs = set()

    # Find overlapping blocks
    common_keys = set(blocks_a.keys()) & set(blocks_b.keys())

    for key in common_keys:
        for idx_a, rec_a in blocks_a[key]:
            for idx_b, rec_b in blocks_b[key]:
                pair_id = (idx_a, idx_b)
                if pair_id in seen_pairs:
                    continue
                seen_pairs.add(pair_id)

                name_a_raw = rec_a.get(name_field, "")
                name_b_raw = rec_b.get(name_field, "")
                name_a_norm = normalize(name_a_raw, entity_type=entity_type)
                name_b_norm = normalize(name_b_raw, entity_type=entity_type)

                score = composite_score(name_a_norm, name_b_norm)
                decision = classify(score, t_high=t_high, t_low=t_low)

                results.append({
                    "name_a": name_a_raw,
                    "name_b": name_b_raw,
                    "name_a_normalized": name_a_norm,
                    "name_b_normalized": name_b_norm,
                    "score": score,
                    "decision": decision,
                    "record_a": rec_a,
                    "record_b": rec_b,
                })

    # Sort by score descending
    results.sort(key=lambda r: r["score"], reverse=True)

    if output_path:
        # Serialize without record_a/record_b for cleaner output
        output = [
            {
                "name_a": r["name_a"],
                "name_b": r["name_b"],
                "score": r["score"],
                "decision": r["decision"],
            }
            for r in results
        ]
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Entity Resolution Pipeline — match records across two files"
    )
    parser.add_argument("--input-a", required=True, help="Path to first record file (CSV/JSON)")
    parser.add_argument("--input-b", required=True, help="Path to second record file (CSV/JSON)")
    parser.add_argument("--name-field", default="name", help="Field name containing entity name")
    parser.add_argument("--entity-type", default="person", choices=["person", "company"])
    parser.add_argument("--t-high", type=float, default=0.85, help="Auto-match threshold")
    parser.add_argument("--t-low", type=float, default=0.60, help="Auto-reject threshold")
    parser.add_argument("--output", default="results.json", help="Output path")
    args = parser.parse_args()

    results = resolve(
        args.input_a, args.input_b,
        name_field=args.name_field,
        entity_type=args.entity_type,
        t_high=args.t_high,
        t_low=args.t_low,
        output_path=args.output,
    )
    matches = sum(1 for r in results if r["decision"] == "MATCH")
    reviews = sum(1 for r in results if r["decision"] == "REVIEW")
    no_match = sum(1 for r in results if r["decision"] == "NO_MATCH")
    print(f"Results: {matches} MATCH, {reviews} REVIEW, {no_match} NO_MATCH")
    print(f"Output written to: {args.output}")


if __name__ == "__main__":
    main()
```

**Step 4: Run tests to verify they pass**

Run: `cd /home/jicwang/EntitySkills && python3 -m pytest entity-resolution/scripts/test_resolve.py -v`
Expected: ALL PASS

**Step 5: Commit**

```bash
git add entity-resolution/scripts/resolve.py entity-resolution/scripts/test_resolve.py
git commit -m "feat: add resolve.py with tests — end-to-end resolution pipeline"
```

---

### Task 4: references/cultural-patterns.md

**Files:**
- Create: `entity-resolution/references/cultural-patterns.md`

**Step 1: Write the reference file**

This is a reference document (~400 lines). Write with table of contents at top, organized by culture:

1. **Table of Contents** — hyperlinked section list
2. **CJK Names** — Pinyin/Wade-Giles/Jyutping variants, family-name-first, simplified/traditional mapping, common surname list (王/李/张), matching rules
3. **Arabic Names** — Mohammed/Muhammad/Mohamed variants table (20+ spellings), al-/el-/ul- article handling, ibn/bin patronymic chains, transliteration rules
4. **Hispanic Names** — Dual surname structure (paterno materno), country-specific usage (Spain vs Mexico vs Argentina), matching strategy (match on either surname)
5. **Patronymic Systems** — bin/binti (Malay), -son/-dóttir (Icelandic), ibn/bint (Arabic), -ov/-ova/-ovna (Slavic), matching rules for each
6. **Korean Romanization** — Revised/McCune-Reischauer variants table, common surname mappings (이→Lee/Yi/Rhee, 김→Kim, 박→Park/Pak), matching strategy
7. **Legal Entity Suffixes** — Comprehensive equivalence table by jurisdiction (UK, US, Germany, Japan, Korea, France, Spain, Netherlands, etc.)

Each section includes:
- **Rules**: Specific transformations to apply during normalization
- **Pitfalls**: What breaks naive matching
- **Examples**: 3-5 realistic pairs per culture

**Step 2: Commit**

```bash
git add entity-resolution/references/cultural-patterns.md
git commit -m "docs: add cultural-patterns.md — CJK, Arabic, Hispanic, patronymic, Korean, legal entities"
```

---

### Task 5: references/algorithms.md

**Files:**
- Create: `entity-resolution/references/algorithms.md`

**Step 1: Write the reference file**

~200 lines covering:

1. **Algorithm Selection Matrix** — Decision table: use Jaro-Winkler for short names, token-based for reordered multi-word names, Levenshtein for typo detection, phonetic for sound-alike names
2. **Composite Scoring** — How to weight signals: name(0.4), address(0.3), DOB(0.2), ID(0.1). How to adjust weights by entity type. When to override with exact-match fields (SSN, passport number)
3. **Threshold Tuning** — T_HIGH/T_LOW defaults (0.85/0.60), how to tune for precision vs recall. Example: high-risk KYC uses T_HIGH=0.90, marketing dedup uses T_HIGH=0.75
4. **Phonetic Algorithms** — Soundex (English-centric, 4-char code), Metaphone (better for English), limitations with non-English (CJK has no phonetic encoding, Arabic Soundex unreliable). When to use: only as supplementary signal, never primary

**Step 2: Commit**

```bash
git add entity-resolution/references/algorithms.md
git commit -m "docs: add algorithms.md — selection matrix, composite scoring, threshold tuning"
```

---

### Task 6: references/blocking-strategies.md

**Files:**
- Create: `entity-resolution/references/blocking-strategies.md`

**Step 1: Write the reference file**

~150 lines covering:

1. **Why Blocking** — Without blocking: 10K x 10K = 100M comparisons. With blocking (avg block size 50): 10K/50 * 50^2 = 500K comparisons (200x reduction)
2. **Blocking Key Recipes** — `first3` (first 3 chars of normalized name), `soundex` (Soundex code), `year` (birth year), `geo` (country/city code), `compound` (first3 + year)
3. **Multi-pass Blocking** — Run pass 1 with `first3`, pass 2 with `soundex`, union the candidate pairs. Catches both spelling variants and phonetic variants
4. **Evaluation** — Pairs completeness = (true pairs in blocks / total true pairs). Target: >95%. How to measure: sample known duplicates, check if they share a block

**Step 2: Commit**

```bash
git add entity-resolution/references/blocking-strategies.md
git commit -m "docs: add blocking-strategies.md — recipes, multi-pass, evaluation"
```

---

### Task 7: SKILL.md — Main Skill File

**Files:**
- Modify: `entity-resolution/SKILL.md`

**Step 1: Write the SKILL.md**

Replace the template with the full skill content (~300 lines):

**Frontmatter:**
```yaml
---
name: entity-resolution
description: >
  Multilingual entity resolution and record matching across cultures and languages.
  Use when deduplicating records, matching customer/company names across datasets,
  or resolving entities with cross-cultural name variants. Handles CJK names
  (Chinese/Japanese/Korean), Arabic transliterations, Hispanic dual surnames,
  patronymic naming (bin/binti/ibn), Korean romanization variants, and legal
  entity suffix normalization. Triggers: record matching, deduplication, entity
  resolution, fuzzy name matching, cross-language matching, merge duplicate records,
  KYC name matching, or any task involving "are these the same person/company?"
---
```

**Body sections (imperative form, concise):**

1. **Quick Start** — 3-step recipe: Normalize → Score → Decide. Show inline example with `normalize.py` and `similarity.py`
2. **Decision Tree** — If data has CJK names → read `references/cultural-patterns.md#cjk`. If data has Arabic → read `#arabic`. If company matching → read `#legal-entities`. If >1000 records → read `references/blocking-strategies.md`
3. **Pipeline Architecture** — ASCII diagram from DESIGN.md. Explain: Blocking → Candidate Generation → Scoring → Classification
4. **Running the Scripts**
   - `python scripts/normalize.py` — usage as library import
   - `python scripts/similarity.py` — usage as library import
   - `python scripts/resolve.py --input-a A.csv --input-b B.csv --output results.json` — CLI usage
5. **Threshold Guide** — Default T_HIGH=0.85, T_LOW=0.60. When to adjust. Link to `references/algorithms.md` for deep-dive
6. **When to Load References** — Clear routing table: scenario → which reference file to read

**Step 2: Commit**

```bash
git add entity-resolution/SKILL.md
git commit -m "feat: write SKILL.md — workflow, decision tree, script usage, threshold guide"
```

---

### Task 8: Integration Test — Full Cultural Matching

**Files:**
- Create: `entity-resolution/scripts/test_integration.py`

**Step 1: Write integration tests**

```python
#!/usr/bin/env python3
"""Integration tests — cross-cultural entity matching end-to-end."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from normalize import normalize
from similarity import composite_score
from resolve import classify

def _match(name_a, name_b, entity_type="person", t_high=0.85, t_low=0.60):
    """Normalize both names and return (score, decision)."""
    a = normalize(name_a, entity_type=entity_type)
    b = normalize(name_b, entity_type=entity_type)
    score = composite_score(a, b)
    return score, classify(score, t_high, t_low)

# --- Arabic transliteration variants ---
def test_arabic_muhammad_mohamed():
    score, decision = _match("Muhammad Ali", "Mohamed Ali")
    assert decision in ("MATCH", "REVIEW"), f"score={score}"

def test_arabic_mohammed_mohammad():
    score, decision = _match("Mohammed Hassan", "Mohammad Hassan")
    assert decision in ("MATCH", "REVIEW"), f"score={score}"

# --- Hispanic dual surnames ---
def test_hispanic_garcia_lopez():
    score, decision = _match("Garcia Lopez", "Lopez Garcia")
    assert decision in ("MATCH", "REVIEW"), f"score={score}"

# --- Legal entity suffixes ---
def test_legal_ltd_vs_limited():
    score, decision = _match(
        "HSBC Holdings Ltd", "HSBC Holdings Limited", entity_type="company"
    )
    assert decision == "MATCH", f"score={score}"

def test_legal_plc_vs_full():
    score, decision = _match(
        "HSBC Holdings plc",
        "HSBC Holdings Public Limited Company",
        entity_type="company"
    )
    assert decision == "MATCH", f"score={score}"

def test_legal_gmbh():
    score, decision = _match(
        "Siemens AG", "Siemens Aktiengesellschaft", entity_type="company"
    )
    assert decision == "MATCH", f"score={score}"

# --- True negatives ---
def test_different_people():
    score, decision = _match("John Smith", "Jane Doe")
    assert decision == "NO_MATCH", f"score={score}"

def test_different_companies():
    score, decision = _match("Apple Inc", "Google LLC", entity_type="company")
    assert decision == "NO_MATCH", f"score={score}"

# --- Same name, different scripts (will need transliteration) ---
def test_accent_matching():
    score, decision = _match("Jose Garcia", "José García")
    assert decision == "MATCH", f"score={score}"

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
```

**Step 2: Run integration tests**

Run: `cd /home/jicwang/EntitySkills && python3 -m pytest entity-resolution/scripts/test_integration.py -v`
Expected: ALL PASS

**Step 3: Run full test suite**

Run: `cd /home/jicwang/EntitySkills && python3 -m pytest entity-resolution/scripts/ -v`
Expected: ALL PASS (all test files)

**Step 4: Commit**

```bash
git add entity-resolution/scripts/test_integration.py
git commit -m "test: add integration tests — cross-cultural matching end-to-end"
```

---

### Task 9: Package the Skill

**Files:**
- Output: `entity-resolution.skill`

**Step 1: Validate and package**

Run: `python3 /home/jicwang/.claude/plugins/cache/anthropic-agent-skills/document-skills/69c0b1a06741/skills/skill-creator/scripts/package_skill.py /home/jicwang/EntitySkills/entity-resolution`

Expected: Validation passes, `.skill` file created.

**Step 2: Fix any validation errors and re-package if needed**

**Step 3: Final commit**

```bash
git add -A
git commit -m "chore: package entity-resolution skill for distribution"
```

---

## Task Summary

| Task | Component | Type | Dependencies |
|------|-----------|------|-------------|
| 1 | scripts/normalize.py | TDD (test → implement) | None |
| 2 | scripts/similarity.py | TDD (test → implement) | None |
| 3 | scripts/resolve.py | TDD (test → implement) | Tasks 1, 2 |
| 4 | references/cultural-patterns.md | Reference doc | None |
| 5 | references/algorithms.md | Reference doc | None |
| 6 | references/blocking-strategies.md | Reference doc | None |
| 7 | SKILL.md | Skill entrypoint | Tasks 1-6 |
| 8 | test_integration.py | Integration tests | Tasks 1-3 |
| 9 | Package skill | Distribution | All above |

**Parallelizable:** Tasks 1+2 (independent scripts), Tasks 4+5+6 (independent docs)
