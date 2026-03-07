# Live Demo Guide — Claude Code With vs Without Skill

## Setup

### Terminal 1: Claude Code WITHOUT the skill
```bash
cd /tmp/demo-no-skill
cp ~/EntitySkills/demo/records_a.csv .
cp ~/EntitySkills/demo/records_b.csv .
claude   # launch Claude Code without entity-resolution skill
```

### Terminal 2: Claude Code WITH the skill
```bash
cd /tmp/demo-with-skill
cp ~/EntitySkills/demo/records_a.csv .
cp ~/EntitySkills/demo/records_b.csv .
claude install ~/EntitySkills/entity-resolution.skill
claude   # launch Claude Code with entity-resolution skill
```

---

## Demo Script (give the SAME prompt to both)

### Prompt 1: Basic matching task
```
I have two CSV files: records_a.csv and records_b.csv containing customer records
from two different systems. Find matching records between them — these are the same
people/companies with different name formats. Write a Python script to match them
and show me the results.
```

**Expected WITHOUT skill:** Claude writes basic fuzzy matching (maybe difflib),
misses most cross-cultural pairs, no legal suffix handling, no cultural awareness.

**Expected WITH skill:** Claude invokes the entity-resolution skill, uses the
normalize → score → classify pipeline, loads cultural-patterns.md for guidance,
produces MATCH/REVIEW/NO_MATCH classifications with scores.

### Prompt 2: Specific cultural challenge
```
Are "Muhammad Ali Al-Hassan" and "Mohamed Ali Alhassan" the same person?
What about "HSBC Holdings PLC" and "HSBC Holdings Public Limited Company"?
```

**Expected WITHOUT skill:** Claude says "probably yes" with general reasoning,
no systematic approach, no confidence score.

**Expected WITH skill:** Claude runs the normalization pipeline, computes composite
scores (0.69 for Arabic, 1.00 for legal entity), classifies as REVIEW and MATCH
respectively, explains WHY using cultural patterns reference.

### Prompt 3: Scale challenge
```
I need to deduplicate 50,000 international customer records. Many have Arabic,
Hispanic, and Korean names. How should I approach this?
```

**Expected WITHOUT skill:** Generic advice about fuzzy matching libraries.

**Expected WITH skill:** Claude loads blocking-strategies.md, recommends dual-pass
blocking (first3 + soundex), suggests threshold presets based on use case (KYC vs
marketing), provides the resolve.py CLI command to run the pipeline.

### Prompt 4: Company matching
```
Match these company names:
- "Siemens Aktiengesellschaft" vs "Siemens AG"
- "Samsung 주식회사" vs "Samsung Co., Ltd."
- "Société Générale S.A." vs "Societe Generale SA"
```

**Expected WITHOUT skill:** Claude might get Siemens right but struggle with
Korean/French legal suffixes.

**Expected WITH skill:** Claude normalizes all legal suffixes using the 40+ suffix
map, strips them before comparison, scores all three as 1.00 MATCH.

---

## Video Flow (5 minutes)

1. **Hook (30s):** "toLowerCase() doesn't work when your customers speak 12 languages"
2. **Run demo.py (60s):** Show the 7% → 100% scoreboard
3. **Side-by-side (120s):** Give Prompt 1 to both terminals, show the difference
4. **Deep dive (60s):** Give Prompt 2, show how the skill explains its reasoning
5. **Close (30s):** Show the architecture, mention 50 tests, zero dependencies

## Key Talking Points

- Built from real-world KYC entity matching experience
- Covers 6 cultural naming systems that trip up every international business
- Progressive disclosure: SKILL.md is lean, references load on demand
- Pure Python stdlib: works everywhere, no install friction
- Three-tier classification maps to real workflows (auto-merge, human queue, reject)
- Domain expertise > coding tricks (cardiologist hackathon pattern)
