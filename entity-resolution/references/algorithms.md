# Entity Resolution: Algorithm Reference

Reference for tuning similarity algorithms and thresholds.
See `scripts/similarity.py` for implementations.

---

## Algorithm Selection Matrix

Use the following table to choose the right algorithm for each matching scenario.

| Scenario | Algorithm | Why |
|---|---|---|
| Short names (< 3 tokens) | Jaro-Winkler | Prefix-sensitive; rewards matching first characters |
| Multi-word names, possible reordering | Token similarity (Jaccard) | Order-independent; treats name as a bag of tokens |
| Typo detection | Levenshtein ratio | Edit-distance-based; quantifies character-level errors |
| Sound-alike names | Phonetic (Soundex) | Groups names by pronunciation; supplementary only |
| General purpose / unknown scenario | Composite score | Weighted combination; balances multiple signals |

### When to Use Each Algorithm

**Jaro-Winkler**
- Best for: `"Jon" vs "John"`, `"Sara" vs "Sarah"`, `"Li" vs "Lee"`
- Strengths: High sensitivity to prefix matches; works well on short strings.
- Weaknesses: Degrades on long multi-word strings; ignores token order.

**Token Similarity (Jaccard)**
- Best for: `"Bank of America" vs "America Bank"`, `"John Michael Smith" vs "Smith, John Michael"`
- Strengths: Order-independent; handles insertions/deletions of whole tokens.
- Weaknesses: Misses character-level typos within tokens; treats each token as atomic.

**Levenshtein Ratio**
- Best for: `"Elisabeth" vs "Elizabeth"`, `"Johansson" vs "Johanson"`, `"Nguyen" vs "Ngyuen"`
- Strengths: Catches single-character insertions, deletions, substitutions.
- Weaknesses: Sensitive to string length differences; expensive on very long strings.

**Phonetic (Soundex)**
- Best for: `"Smith" vs "Smyth"`, `"Catherine" vs "Katherine"`, `"Schmidt" vs "Smith"`
- Strengths: Catches pronunciation-equivalent variants.
- Weaknesses: English-centric; unreliable for non-Latin scripts; coarse grouping.

**Composite Score**
- Best for: Unknown name characteristics, production pipelines, general matching.
- Strengths: Balances multiple signals; robust to varied error types.
- Weaknesses: Requires weight tuning; slightly slower than single-algorithm approaches.

---

## Composite Scoring

### Multi-Field Scoring

Weight each field by its reliability as an identifier. Sum the weighted scores and normalize to [0, 1].

| Field | Default Weight | Rationale |
|---|---|---|
| Name | 0.40 | Primary identifier but subject to variation |
| Address | 0.30 | Moderately reliable; formatting varies |
| Date of birth | 0.20 | Highly reliable when present |
| ID number | 0.10 | Low weight because often missing; but see override rules below |

Formula: `score = (name_w * name_sim) + (addr_w * addr_sim) + (dob_w * dob_sim) + (id_w * id_sim)`

### Single-Field Scoring (Name Only)

When only a name field is available, compute an internal composite from sub-algorithms.

| Sub-Algorithm | Default Weight |
|---|---|
| Jaro-Winkler | 0.35 |
| Levenshtein ratio | 0.25 |
| Token similarity | 0.25 |
| Phonetic | 0.15 |

Formula: `name_sim = (0.35 * jw) + (0.25 * lev) + (0.25 * tok) + (0.15 * phon)`

### Adjusting Weights by Entity Type

**Person entities** — Boost phonetic weight. Names sound alike across cultures and transliterations.
- Recommended: `jaro_winkler=0.30, levenshtein=0.25, token=0.20, phonetic=0.25`

**Company entities** — Boost token weight. Word order varies; abbreviations are common.
- Recommended: `jaro_winkler=0.25, levenshtein=0.20, token=0.40, phonetic=0.15`

### Override Rules

Apply overrides before composite scoring. An exact match on a strong identifier bypasses the score entirely.

| Identifier | Action |
|---|---|
| SSN (exact match) | Auto-MATCH regardless of name score |
| Passport number (exact match) | Auto-MATCH regardless of name score |
| Tax ID (exact match) | Auto-MATCH regardless of name score |

Rationale: These identifiers are unique by design. A name mismatch alongside an exact ID match typically indicates a name change, typo, or alias — not a different entity.

### Combination Method

1. Compute each sub-score independently on the [0, 1] scale.
2. Multiply each sub-score by its weight.
3. Sum the weighted sub-scores.
4. The result is already normalized to [0, 1] if weights sum to 1.0.
5. Compare the final score against T_HIGH and T_LOW thresholds.

---

## Threshold Tuning

### Default Thresholds

| Threshold | Default | Meaning |
|---|---|---|
| T_HIGH | 0.85 | Score >= T_HIGH → MATCH |
| T_LOW | 0.60 | T_LOW <= score < T_HIGH → REVIEW |
| Below T_LOW | — | Score < T_LOW → NO MATCH |

### Precision vs Recall Tradeoff

| Change | Effect | Risk |
|---|---|---|
| Raise T_HIGH | Fewer false positives | More false negatives (missed matches) |
| Lower T_HIGH | More matches caught | More false positives (bad merges) |
| Raise T_LOW | Smaller review queue | Some borderline matches auto-rejected |
| Lower T_LOW | Larger review queue | Wastes reviewer time on clear non-matches |

### Use-Case Presets

| Use Case | T_HIGH | T_LOW | Strategy |
|---|---|---|---|
| KYC / AML (high risk) | 0.90 | 0.70 | Conservative — human reviews more pairs |
| Marketing deduplication | 0.75 | 0.50 | Aggressive — minimize missed duplicates |
| Data migration | 0.80 | 0.55 | Balanced — moderate review queue |

### How to Calibrate

1. Prepare a labeled sample (ground-truth match/non-match pairs).
2. Run the composite scorer on the sample via `scripts/similarity.py`.
3. Compute precision and recall at the current thresholds.
4. Adjust thresholds iteratively:
   - Too many false positives → raise T_HIGH by 0.05.
   - Too many false negatives → lower T_HIGH by 0.05.
   - Review queue too large → raise T_LOW by 0.05.
   - Review queue too small (missing borderline cases) → lower T_LOW by 0.05.
5. Re-measure. Stop when precision and recall meet the use-case target.

### Decision Matrix: Which Threshold to Change First

| Error Type Observed | First Action |
|---|---|
| False positives (bad merges) | Raise T_HIGH |
| False negatives (missed matches) | Lower T_HIGH |
| Review queue overload | Raise T_LOW |
| Borderline matches auto-rejected | Lower T_LOW |

---

## Phonetic Algorithms

### Algorithm Comparison

| Algorithm | Code Length | Language Support | Quality |
|---|---|---|---|
| Soundex | 4 characters | English-centric | Coarse grouping |
| Metaphone | Variable | English (improved rules) | Better than Soundex |
| Double Metaphone | Variable (2 codes) | English + some non-English | Best general-purpose phonetic |

### How They Work

**Soundex** — Retain the first letter, convert remaining consonants to digits, drop vowels. Produces a 4-character code (e.g., `Smith → S530`, `Smyth → S530`).

**Metaphone** — Apply English pronunciation rules more aggressively. Handles silent letters, `ph→f`, `ck→k`, etc. Variable-length output.

**Double Metaphone** — Generate two codes: a primary (most likely pronunciation) and an alternate. Match if either code matches. Handles some Germanic, Slavic, and Romance name patterns.

### Language Limitations

| Language Family | Phonetic Viability | Notes |
|---|---|---|
| English / Germanic | High | Soundex, Metaphone, Double Metaphone all effective |
| Romance (Spanish, Italian, French) | Moderate | Double Metaphone handles common patterns |
| Arabic | Low | Transliteration variants (`Mohammed`, `Muhammad`, `Mohamed`) do not map to consistent codes |
| CJK (Chinese, Japanese, Korean) | None | Character-based writing systems; no phonetic alphabet to encode |
| South Asian (Hindi, Tamil, etc.) | Low | Romanization is inconsistent; phonetic codes unreliable |

### Recommendation

Use phonetic similarity as a **supplementary signal only**. Assign weight 0.10-0.15 in the composite score. Never use as the primary matcher — false positive rates are too high when used alone due to coarse grouping.
