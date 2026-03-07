# Blocking Strategies

## Why Blocking

Consider a dataset of 10,000 records. Naive pairwise comparison produces
10,000 x 10,000 / 2 = 50 million candidate pairs. At 1 ms per comparison,
that takes ~14 hours. Scale to 100K records and the problem becomes
intractable (~5 billion pairs).

Blocking partitions records into groups (blocks) using a cheap key function.
Only records sharing the same block key are compared. With an average block
size of 50 across 200 blocks, the comparison count drops to roughly
200 x (50 x 49 / 2) = ~245,000 pairs -- a 200x reduction.

The fundamental trade-off is **speed vs recall**. Aggressive blocking
(small blocks) is fast but risks placing true matching pairs in different
blocks, causing missed matches. Conservative blocking (large blocks)
preserves recall but reduces the speed gain.

Design blocking with this principle: it is acceptable to keep false
positives in the candidate set (the matcher handles them), but false
negatives at the blocking stage are irrecoverable.

Choose a blocking strategy based on the cost of a missed match. For
compliance screening (KYC/AML), err toward larger blocks. For deduplication
of marketing lists, tighter blocks are acceptable.

---

## Blocking Key Recipes

Use the following recipes as building blocks. Combine them for multi-pass
or compound strategies.

| Key | Function | Example Input | Example Key | Pros | Cons |
|-----|----------|---------------|-------------|------|------|
| `first3` | First 3 chars of normalized name | `"Mohamed Ali"` | `moh` | Simple, fast, language-agnostic | Misses phonetic variants (`Muhammad` -> `muh` vs `Mohamed` -> `moh`) |
| `soundex` | Soundex code of first token | `"Muhammad"` / `"Mohamed"` | `M530` / `M530` | Catches phonetic variants | Large blocks for common codes (e.g., `S530` for Smith/Schmidt) |
| `year` | Birth year extracted from DOB | `"1985-03-12"` | `1985` | Highly selective (~80-100 per year block) | Requires date-of-birth field; missing DOB = missed pair |
| `geo` | Country or city code | `"New York, US"` | `US` | Good when geographic data is available | Low selectivity for large countries |
| `compound` | Concatenation of multiple keys | `"Mohamed", 1985` | `moh1985` | Very selective, high precision | Inherits all failure modes of component keys |

### Recipe Details

**`first3`** -- Normalize the name (lowercase, strip diacritics, remove
punctuation), then take the first 3 characters. Apply to the full name or
the first token depending on the data.

**`soundex`** -- Compute the Soundex code of the first name token. Map
characters to digits per the standard algorithm. Particularly useful for
English and European names.

**`year`** -- Extract the 4-digit birth year. When DOB is missing, assign a
sentinel key (e.g., `"XXXX"`) so those records still participate in a
catch-all block.

**`geo`** -- Use ISO 3166-1 alpha-2 country codes or city identifiers.
Combine with another key to reduce block size for large countries.

**`compound`** -- Concatenate two or more keys with a separator:
`f"{first3}|{year}"`. This multiplies selectivity but also multiplies the
chance of splitting true pairs.

---

## Multi-pass Blocking

A single blocking key cannot catch all variation types. Multi-pass blocking
runs several passes with different keys and unions the resulting candidate
pairs.

### Strategy

1. Run Pass 1 with key `first3`. Collect all candidate pairs.
2. Run Pass 2 with key `soundex`. Collect all candidate pairs.
3. Take the union of pairs from both passes.
4. Deduplicate using a `seen_pairs` set keyed on sorted record-ID tuples.

### Example

```
Pass 1 (first3):
  "Mohamed Ali"  -> block "moh"
  "Mohammed Ali" -> block "moh"   <- matched
  "Muhammad Ali" -> block "muh"   <- missed

Pass 2 (soundex):
  "Mohamed Ali"  -> block "M530"
  "Mohammed Ali" -> block "M530"  <- matched (duplicate, already seen)
  "Muhammad Ali" -> block "M530"  <- matched (new pair recovered)
```

Pass 1 catches spelling variants sharing the same prefix. Pass 2 recovers
phonetic variants that differ in prefix but share the same sound.

### Implementation

Maintain a set of canonical pair keys to avoid duplicate comparisons:

```python
seen_pairs = set()
for block_key_fn in [first3, soundex]:
    blocks = build_blocks(records, block_key_fn)
    for block in blocks.values():
        for i, j in combinations(block, 2):
            pair = (min(i.id, j.id), max(i.id, j.id))
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                compare(i, j)
```

See `scripts/resolve.py` for the production implementation of dual-pass
blocking.

### When to Use Multi-pass

Use multi-pass blocking when recall is critical -- KYC onboarding, AML
screening, sanctions list matching. The additional computation cost (roughly
proportional to the number of passes) is justified by the reduction in
missed matches.

For low-stakes deduplication, a single well-chosen key often suffices.

---

## Evaluation

Measure blocking quality with two metrics: **Pairs Completeness** and
**Reduction Ratio**.

### Pairs Completeness (PC)

```
PC = (true matching pairs found in candidate set) / (total true matching pairs)
```

Target PC > 95% for general deduplication. Target PC > 99% for compliance
and regulatory applications.

### Reduction Ratio (RR)

```
RR = 1 - (candidate pairs generated / total possible pairs)
```

Target RR > 90%. Values below 90% indicate the blocking is too loose and
the matcher will be slow.

### How to Measure

1. Take a labeled sample of known duplicate pairs (ground truth).
2. Run the blocking strategy and generate candidate pairs.
3. Check how many ground-truth pairs appear in the candidate set (PC).
4. Count total candidate pairs and compute RR.

### Tuning Guidelines

| Problem | Action |
|---------|--------|
| PC too low (missing true pairs) | Add more blocking passes or use less selective keys |
| RR too low (too many candidates) | Use more selective keys or compound keys |
| Both PC and RR acceptable but matcher slow | Increase key selectivity while monitoring PC |
| PC near 100% but RR near 0% | Blocking is essentially disabled; choose a real key |

Balance PC and RR by iterating: start with a high-recall configuration,
then tighten keys until RR reaches an acceptable level without dropping PC
below the target threshold.
