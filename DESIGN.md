# Entity Resolution & Record Matching Skill — Design Document

> "The skill that turns Claude into a multilingual record matching expert — because toLowerCase() doesn't work when your customers speak 12 languages"

## Overview

A Claude Code skill that teaches entity resolution and record matching across languages and cultures. When invoked, Claude gains procedural knowledge for deduplicating international records — CJK names, Arabic transliterations, Hispanic dual surnames, patronymics, legal entity suffixes, and more.

**Track:** Claude Code Skills Hackathon — Track A (Build a Skill)

## Problem Statement

String equality fails on cross-cultural data:
- `方秀宝` ≠ `Fang Xiubao` ≠ `Hsiu-Pao Fang` (same person)
- `Mohammed` ≠ `Muhammad` ≠ `Mohamed` (same name)
- `HSBC Holdings plc` ≠ `HSBC Holdings Public Limited Company` (same entity)

Any company with international customer/partner data needs entity resolution. This skill makes Claude a domain expert in multilingual record matching.

## Skill Structure

```
entity-resolution/
├── SKILL.md                          # Core workflow + trigger description (~300 lines)
├── references/
│   ├── cultural-patterns.md          # CJK, Arabic, Hispanic, patronymic rules (~400 lines)
│   ├── algorithms.md                 # Similarity algorithms + threshold tuning (~200 lines)
│   └── blocking-strategies.md        # Blocking keys for scale (~150 lines)
└── scripts/
    ├── normalize.py                  # Text normalization utilities
    ├── similarity.py                 # Similarity scoring functions
    └── resolve.py                    # Full resolution pipeline
```

## Design Decisions

### 1. Progressive Disclosure (3 reference files)

SKILL.md stays lean. Cultural patterns, algorithms, and blocking strategies load only when the task requires them. A CJK name matching query loads `cultural-patterns.md` but not `blocking-strategies.md`.

### 2. Pure Python, No ML Dependencies

Scripts use only Python 3.8+ stdlib (`unicodedata`, `difflib`, `csv`, `json`). No `pandas`, no `sklearn`, no `torch`. This ensures:
- Universal portability (works on any machine with Python)
- No install step
- Deterministic behavior

### 3. Scripts for Determinism

Normalization and similarity scoring need exact, tested code — not regenerated each time Claude is invoked. Scripts are reusable across sessions.

### 4. Three-Tier Classification

Every candidate pair gets classified:
- **MATCH** (score >= T_HIGH): Auto-merge
- **REVIEW** (T_LOW < score < T_HIGH): Human review queue
- **NO_MATCH** (score <= T_LOW): Auto-reject

Default thresholds: T_HIGH=0.85, T_LOW=0.60 (configurable).

### 5. Cultural Patterns as Reference, Not Hardcoded

Easy to extend with new cultures. Each culture section is self-contained with rules and examples.

## Component Design

### SKILL.md (~300 lines)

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

**Body sections:**
1. Quick Start — 3-step workflow: Normalize -> Score -> Decide
2. Decision Tree — Route to the right reference file based on data characteristics
3. Pipeline Architecture — Blocking -> Candidate Generation -> Scoring -> Threshold -> Output
4. Script Usage — How to run normalize.py, similarity.py, resolve.py with examples
5. Threshold Guide — T_HIGH/T_LOW tuning guidance
6. Reference Routing — "If CJK names -> read cultural-patterns.md#cjk"

### references/cultural-patterns.md (~400 lines)

Table of contents at top. Sections:

| Section | Key Content | Example Pairs |
|---------|-------------|---------------|
| CJK Names | Pinyin/Wade-Giles/Jyutping, family-name-first, character simplification | 方秀宝 = Fang Xiubao = Hsiu-Pao Fang |
| Arabic Names | Transliteration variants, al-/el- article, patronymic chains | Mohammed = Muhammad = Mohamed |
| Hispanic Names | Dual surname (paterno + materno), country-specific usage | Garcia Lopez vs Lopez Garcia |
| Patronymic Systems | bin/binti (Malay), -son/-dottir (Icelandic), ibn/bint (Arabic) | Ahmad bin Abdullah |
| Korean Romanization | Revised/McCune-Reischauer/Yale, common surname mappings | Lee = Yi = Rhee = 이 |
| Legal Entities | Suffix equivalence maps across jurisdictions | Ltd = Limited = Co.,Ltd = GmbH |

Each section includes:
- Matching rules (what transformations to apply)
- Common pitfalls (what breaks naive matching)
- Normalization recommendations (what to feed into similarity scoring)

### references/algorithms.md (~200 lines)

| Section | Content |
|---------|---------|
| Algorithm Selection Matrix | When Jaro-Winkler vs Levenshtein vs token-based vs phonetic |
| Composite Scoring | Weighted multi-signal: name(0.4) + address(0.3) + DOB(0.2) + ID(0.1) |
| Threshold Tuning | Setting T_HIGH/T_LOW, precision-recall tradeoffs |
| Phonetic Algorithms | Soundex, Metaphone, limitations with non-English |

### references/blocking-strategies.md (~150 lines)

| Section | Content |
|---------|---------|
| Why Blocking | O(n^2) -> O(n*b) complexity reduction |
| Blocking Key Recipes | First-3-chars, phonetic, date-based, geographic, compound |
| Multi-pass Blocking | Multiple passes to catch different match types |
| Evaluation | Pairs completeness metric |

### scripts/normalize.py

**Functions:**
- `unicode_normalize(text)` — NFKD decomposition + accent stripping
- `case_fold(text)` — Locale-aware lowercasing
- `normalize_legal_suffix(text)` — Map Ltd/Limited/GmbH etc. to canonical form
- `normalize_whitespace(text)` — Collapse whitespace, strip punctuation
- `transliterate(text)` — Fallback ASCII transliteration
- `normalize(text, entity_type='person')` — Full pipeline combining above

**I/O:** `str -> str`

### scripts/similarity.py

**Functions:**
- `jaro_winkler(s1, s2)` — Jaro-Winkler distance
- `levenshtein_ratio(s1, s2)` — Normalized Levenshtein similarity
- `token_similarity(s1, s2)` — Jaccard on token sets
- `phonetic_match(s1, s2)` — Soundex/Metaphone comparison
- `composite_score(s1, s2, weights=None)` — Weighted combination of above

**I/O:** `(str, str) -> float [0, 1]`

### scripts/resolve.py

**Functions:**
- `load_records(path)` — Load CSV or JSON records
- `build_blocking_keys(records, strategy)` — Generate blocking keys
- `score_candidates(block, scorer)` — Score all pairs within a block
- `classify(score, t_high, t_low)` — MATCH/REVIEW/NO_MATCH
- `resolve(file_a, file_b, config)` — Full end-to-end pipeline

**I/O:** `(file_path, file_path, config_dict) -> results_file`

**CLI usage:**
```bash
python resolve.py --input-a records_a.csv --input-b records_b.csv \
  --t-high 0.85 --t-low 0.60 --output results.json
```

## Data Flow

```
Input Records (CSV/JSON)
        |
        v
  +-------------+
  |  Normalize   |  <- scripts/normalize.py
  |  (per record)|     Unicode NFKD, case fold, suffix map
  +------+------+
         |
         v
  +-------------+
  |   Block      |  <- references/blocking-strategies.md
  |  (partition) |     Group by blocking key to avoid O(n^2)
  +------+------+
         |
         v
  +-------------+
  |   Score      |  <- scripts/similarity.py
  |  (pair-wise) |     Jaro-Winkler + token + phonetic
  +------+------+
         |
         v
  +-------------+
  |  Classify    |  <- Thresholds from references/algorithms.md
  |  (decide)    |     score >= T_HIGH -> MATCH
  |              |     score <= T_LOW  -> NO_MATCH
  |              |     else            -> REVIEW
  +------+------+
         |
         v
   Output: Matched pairs + scores + decisions
```

## Testing Strategy

### Unit Tests
Each function in normalize.py and similarity.py tested with pytest.

### Cultural Pattern Tests
20+ name pairs across cultures, verifying high similarity scores:
```
("方秀宝", "Fang Xiubao")                    -> MATCH
("Muhammad Ali", "Mohamed Ali")               -> MATCH
("Garcia Lopez", "Lopez Garcia")              -> MATCH
("이민호", "Lee Minho")                        -> MATCH
("Ahmad bin Abdullah", "Ahmad Abdullah")       -> REVIEW
("HSBC Holdings plc", "HSBC Holdings Public Limited Company") -> MATCH
("John Smith", "Jane Smith")                  -> NO_MATCH
```

### End-to-End Test
Small CSV with known duplicates. Verify resolve.py produces correct output.

### Skill Trigger Test
Manual testing: verify description triggers correctly for various phrasings in Claude Code.

## Competitive Analysis

- Zero existing entity resolution skills in the Claude Code ecosystem (confirmed)
- Zero IP risk — all algorithms are published, cross-cultural naming is public-domain linguistics
- Universal applicability — any company with international data needs this

## Success Criteria

1. Skill triggers correctly on entity resolution / record matching queries
2. Scripts run without external dependencies on Python 3.8+
3. Cultural patterns cover 6+ naming systems with correct matching rules
4. End-to-end pipeline processes CSV input and produces classified output
5. Hackathon judges see clear domain expertise and real-world applicability
