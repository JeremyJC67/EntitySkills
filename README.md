# Entity Resolution & Record Matching

**A Claude Code skill that turns Claude into a multilingual record matching expert.**

> `toLowerCase()` doesn't work when your customers speak 12 languages.

## The Problem

Your CRM says `Muhammad Ali Al-Hassan`. Your partner's system says `Mohamed Ali Alhassan`. String equality says **no match**. Your compliance team says **find them**.

This happens everywhere international records exist: KYC screening, data migration, customer dedup, partner onboarding. Standard string comparison fails on:

- Arabic transliteration variants (Muhammad = Mohamed = Mohammed)
- Legal entity suffixes (HSBC Holdings PLC = HSBC Holdings Public Limited Company)
- Hispanic dual surnames (Garcia Lopez = Lopez Garcia)
- Accented characters (Bjork Gudmundsdottir = Bjork Guemundsdottir)
- Patronymic naming (Ahmad bin Abdullah = Ahmad Abdullah)

## The Result

```
Approach                             Found   Recall
──────────────────────────────────────────────────
String equality (==)                 1/14       7%
toLowerCase()                        1/14       7%
Strip punctuation + lower            1/14       7%
──────────────────────────────────────────────────
Entity Resolution Skill             14/14     100%
```

**7% to 100% recall.** Zero false positives. Run `python demo/demo.py` to see it live.

## Quick Start

### Install the Skill

```bash
claude install entity-resolution.skill
```

### Run the Demo

```bash
python demo/demo.py
```

### Use in Your Project

```python
from normalize import normalize
from similarity import composite_score

# Arabic transliteration
a = normalize("Muhammad Ali Al-Hassan", entity_type="person")
b = normalize("Mohamed Ali Alhassan", entity_type="person")
score = composite_score(a, b)  # 0.69 → REVIEW

# Legal entity matching
a = normalize("Siemens Aktiengesellschaft", entity_type="company")
b = normalize("Siemens AG", entity_type="company")
score = composite_score(a, b)  # 1.00 → MATCH
```

### CLI Pipeline

```bash
python entity-resolution/scripts/resolve.py \
  --input-a records_a.csv \
  --input-b records_b.csv \
  --t-high 0.85 --t-low 0.60 \
  --output results.json
```

## What the Skill Covers

| Cultural System | What It Handles | Example |
|----------------|-----------------|---------|
| Arabic | 20+ transliteration variants, al-/el- articles, ibn/bin patronymics | Muhammad = Mohamed = Mohammed |
| Hispanic | Dual surnames, compound first names, married names | Garcia Lopez = Lopez Garcia |
| Legal Entities | 40+ suffixes across 14 jurisdictions | Ltd = Limited = PLC = GmbH = AG = 株式会社 |
| Patronymics | Malay bin/binti, Icelandic -son/-dottir, Slavic -ov/-ova | Ahmad bin Abdullah = Ahmad Abdullah |
| Korean | Revised/McCune-Reischauer romanization (same-script) | Samsung 주식회사 = Samsung Co., Ltd. |
| Latin Extended | Accent stripping, special characters | Bjork Gudmundsdottir = Bjork Gudmundsdottir |

### Known Frontier

Cross-script matching (Hangul/Hanzi/Kanji to Latin) requires external transliteration libraries (`pypinyin`, `hangul-romanize`). The skill documents these patterns in `references/cultural-patterns.md` and is designed to integrate with them.

## Architecture

```
Input Records (CSV/JSON)
       |
       v
 ┌───────────┐
 │ Normalize  │  Unicode NFKD, case fold, legal suffix stripping
 └─────┬─────┘
       v
 ┌───────────┐
 │   Block    │  Partition by blocking key (first3 + soundex)
 └─────┬─────┘
       v
 ┌───────────┐
 │   Score    │  Jaro-Winkler + Levenshtein + Token + Phonetic
 └─────┬─────┘
       v
 ┌───────────┐
 │ Classify   │  MATCH (>=0.85) | REVIEW (0.50-0.85) | NO_MATCH (<=0.50)
 └─────┬─────┘
       v
  Output: matched pairs + scores + decisions
```

**Pure Python 3.8+ stdlib.** Zero external dependencies. Works on any machine with Python.

## Skill Structure

```
entity-resolution/
├── SKILL.md                        # Entry point — workflow, decision tree, script usage
├── references/
│   ├── cultural-patterns.md        # CJK, Arabic, Hispanic, patronymic, Korean, legal
│   ├── algorithms.md               # Algorithm selection, composite scoring, thresholds
│   └── blocking-strategies.md      # Blocking keys for performance at scale
└── scripts/
    ├── normalize.py                # Unicode normalization, legal suffix stripping
    ├── similarity.py               # Jaro-Winkler, Levenshtein, Soundex, composite
    ├── resolve.py                  # End-to-end pipeline (CLI + library)
    └── test_*.py                   # 50 tests across all modules
```

**Progressive disclosure:** SKILL.md stays lean (~185 lines). Reference files load only when needed — CJK query loads `cultural-patterns.md`, algorithm tuning loads `algorithms.md`.

## Design Decisions

| Decision | Why |
|----------|-----|
| Pure stdlib | Universal portability, zero install friction |
| Three-tier classification | MATCH/REVIEW/NO_MATCH maps to real workflows (auto-merge, human queue, reject) |
| Dual-pass blocking | first3 + soundex union catches both spelling and phonetic variants |
| Progressive disclosure | SKILL.md stays small, references load on demand |
| Cultural patterns as reference docs | Easy to extend with new cultures without touching code |

## Testing

```bash
# Run all 50 tests
python -m pytest entity-resolution/scripts/ -v

# Run integration tests only (cross-cultural matching)
python -m pytest entity-resolution/scripts/test_integration.py -v
```

## Built With

Domain expertise from real-world KYC entity matching across cultures. All algorithms are published academic work. Cross-cultural naming patterns are public-domain linguistics. The skill teaches orchestration methodology — how to combine these techniques effectively.

---

*Built for the Claude Code Skills Hackathon — Track A*
