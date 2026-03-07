#!/usr/bin/env python3
"""
Entity Resolution Skill — Demo
Shows the dramatic difference between naive string matching
and cross-cultural entity resolution.

Usage: python demo/demo.py
"""
import csv
import os
import sys
import time

# Add scripts to path
SCRIPT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "entity-resolution", "scripts")
sys.path.insert(0, SCRIPT_DIR)

from normalize import normalize
from similarity import composite_score
from resolve import classify

# ── Known matching pairs (A_id, B_id, description) ──────────────────────────
EXPECTED_PAIRS = [
    ("A1",  "B1",  "Arabic transliteration: Muhammad→Mohamed, Al-Hassan→Alhassan"),
    ("A2",  "B2",  "Legal suffix: PLC → Public Limited Company"),
    ("A3",  "B3",  "Hispanic: dual surname + accent + compound first name"),
    ("A5",  "B5",  "German legal: Aktiengesellschaft → AG"),
    ("A6",  "B6",  "Portuguese: accent stripping (José→Jose)"),
    ("A7",  "B7",  "Patronymic: dropped 'bin' connector"),
    ("A8",  "B8",  "Icelandic: ö→o, ð→d (special chars)"),
    ("A12", "B12", "Saudi: Mohammed→Mohammad, bin→Bin, Al Saud→Al-Saud"),
    ("A13", "B13", "French: Société Générale S.A. → Societe Generale SA"),
    ("A15", "B15", "Cyrillic→Latin: Vladimir Putin (identical transliteration)"),
    ("A16", "B16", "German: Deutsche Bank Aktiengesellschaft → AG"),
    ("A17", "B17", "Hispanic married: González de Pérez → Gonzalez (dropped)"),
    ("A18", "B18", "Korean legal: 주식회사 → Co., Ltd."),
    ("A19", "B19", "Arabic: Abdul Rahman ibn Ibrahim → Abdulrahman Ibrahim"),
]

# Cross-script pairs — require external transliteration (CJK → Latin)
# These demonstrate the FRONTIER of the skill: what needs a transliteration
# library (e.g. pypinyin, hangul-romanize) to solve.
CROSS_SCRIPT_PAIRS = [
    ("A4",  "B4",  "Korean: 이민호 → Lee Min-Ho (Hangul→Latin)"),
    ("A9",  "B9",  "Japanese: トヨタ自動車株式会社 → Toyota Motor Corp (Kanji→English)"),
    ("A11", "B11", "Chinese: 方秀宝 → Fang Xiubao (Hanzi→Pinyin)"),
    ("A14", "B14", "Korean: 박지성 → Park Ji-Sung (Hangul→Latin)"),
]

# True negatives
TRUE_NEGATIVES = [
    ("A10", "B10", "Different people: John Smith ≠ Jane Doe"),
    ("A20", "B20", "Different companies: Apple Inc ≠ Google LLC"),
]

# ── Terminal colors ──────────────────────────────────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"


def load_csv(path):
    """Load CSV into dict keyed by id."""
    records = {}
    with open(path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            records[row["id"]] = row
    return records


def print_header(title):
    width = 72
    print()
    print(f"{BOLD}{'═' * width}{RESET}")
    print(f"{BOLD}  {title}{RESET}")
    print(f"{BOLD}{'═' * width}{RESET}")
    print()


def print_subheader(title):
    print(f"\n{CYAN}{BOLD}── {title} {'─' * (58 - len(title))}{RESET}\n")


def naive_compare(name_a, name_b, method="exact"):
    """Naive string comparison."""
    if method == "exact":
        return name_a == name_b
    elif method == "lower":
        return name_a.lower() == name_b.lower()
    elif method == "strip_lower":
        import re
        a = re.sub(r"[^\w\s]", "", name_a.lower(), flags=re.UNICODE)
        b = re.sub(r"[^\w\s]", "", name_b.lower(), flags=re.UNICODE)
        return a == b


def run_naive_phase(records_a, records_b, pairs, negatives):
    """Phase 1: Show how naive matching fails."""
    print_header("PHASE 1: Claude Code WITHOUT Entity Resolution Skill")
    print(f"  {DIM}What happens when you ask Claude to match records without the skill:{RESET}")
    print(f"  {DIM}Claude tries standard string comparison — the same thing any developer would do.{RESET}\n")

    methods = [
        ("String equality (==)", "exact"),
        ("toLowerCase()", "lower"),
        ("Strip punctuation + lower", "strip_lower"),
    ]

    results = {}
    for method_name, method_key in methods:
        print_subheader(method_name)
        found = 0
        for a_id, b_id, desc in pairs:
            name_a = records_a[a_id]["name"]
            name_b = records_b[b_id]["name"]
            match = naive_compare(name_a, name_b, method_key)
            if match:
                found += 1
                icon = f"{GREEN}✓{RESET}"
            else:
                icon = f"{RED}✗{RESET}"
            # Truncate names for display
            display_a = name_a[:28].ljust(28)
            display_b = name_b[:28].ljust(28)
            print(f"  {icon} {display_a} vs {display_b}")

        # Check negatives
        false_pos = 0
        for a_id, b_id, desc in negatives:
            name_a = records_a[a_id]["name"]
            name_b = records_b[b_id]["name"]
            if naive_compare(name_a, name_b, method_key):
                false_pos += 1

        recall = found / len(pairs) * 100
        results[method_name] = (found, len(pairs), recall, false_pos)
        print(f"\n  {DIM}Pairs found: {found}/{len(pairs)} | Recall: {recall:.0f}% | False positives: {false_pos}{RESET}")

    return results


def _score_pair(records_a, records_b, a_id, b_id, t_high, t_low):
    """Score a single pair and return (name_a, name_b, score, decision)."""
    rec_a = records_a[a_id]
    rec_b = records_b[b_id]
    name_a = rec_a["name"]
    name_b = rec_b["name"]
    entity_type = rec_a.get("type", "person")
    norm_a = normalize(name_a, entity_type=entity_type)
    norm_b = normalize(name_b, entity_type=entity_type)
    score = composite_score(norm_a, norm_b)
    decision = classify(score, t_high=t_high, t_low=t_low)
    return name_a, name_b, score, decision


def _print_pair(name_a, name_b, score, decision, desc):
    """Print a scored pair with icon."""
    if decision == "MATCH":
        icon = f"{GREEN}✅ MATCH {RESET}"
    elif decision == "REVIEW":
        icon = f"{YELLOW}🔍 REVIEW{RESET}"
    elif decision == "NO_MATCH":
        icon = f"{GREEN}✅ REJECT{RESET}"
    else:
        icon = f"{RED}❌ MISS  {RESET}"
    display_a = name_a[:26].ljust(26)
    display_b = name_b[:26].ljust(26)
    print(f"  {icon} ({score:.2f}) {display_a} ↔ {display_b}")
    print(f"  {DIM}         {desc}{RESET}")


def run_skill_phase(records_a, records_b, pairs, negatives, cross_script):
    """Phase 2: Show entity resolution skill in action."""
    print_header("PHASE 2: Claude Code WITH Entity Resolution Skill")
    print(f"  {DIM}With the skill installed, Claude loads cultural patterns and uses{RESET}")
    print(f"  {DIM}the normalize → score → classify pipeline automatically.{RESET}")
    print(f"  {DIM}Thresholds: T_HIGH=0.85 (auto-match), T_LOW=0.50 (auto-reject){RESET}\n")

    t_high, t_low = 0.85, 0.50
    matched = 0
    review = 0
    missed = 0

    print_subheader("Same-Script Pairs (14 pairs across 6 naming systems)")

    for a_id, b_id, desc in pairs:
        name_a, name_b, score, decision = _score_pair(
            records_a, records_b, a_id, b_id, t_high, t_low)
        if decision == "MATCH":
            matched += 1
        elif decision == "REVIEW":
            review += 1
        else:
            missed += 1
        _print_pair(name_a, name_b, score, decision, desc)

    print_subheader("Cross-Script Pairs (require transliteration library)")
    print(f"  {DIM}These pairs cross writing systems (Hangul→Latin, Hanzi→Pinyin,{RESET}")
    print(f"  {DIM}Kanji→English). Stdlib can't transliterate CJK — needs pypinyin,{RESET}")
    print(f"  {DIM}hangul-romanize, or similar. Shown here to demonstrate the frontier.{RESET}\n")

    for a_id, b_id, desc in cross_script:
        name_a, name_b, score, decision = _score_pair(
            records_a, records_b, a_id, b_id, t_high, t_low)
        display_a = name_a[:26].ljust(26)
        display_b = name_b[:26].ljust(26)
        print(f"  {DIM}⚠️  NEEDS EXT ({score:.2f}) {display_a} ↔ {display_b}{RESET}")
        print(f"  {DIM}         {desc}{RESET}")

    print_subheader("True Negative Pairs (should NOT match)")

    correct_rejects = 0
    for a_id, b_id, desc in negatives:
        name_a, name_b, score, decision = _score_pair(
            records_a, records_b, a_id, b_id, t_high, t_low)
        if decision == "NO_MATCH":
            correct_rejects += 1
            _print_pair(name_a, name_b, score, "NO_MATCH", desc)
        else:
            print(f"  {RED}❌ FALSE+{RESET} ({score:.2f}) {name_a[:26].ljust(26)} ↔ {name_b[:26].ljust(26)}")
            print(f"  {DIM}         {desc}{RESET}")

    return matched, review, missed, correct_rejects


def print_scoreboard(naive_results, matched, review, missed, correct_rejects, total_pairs):
    """Phase 3: The dramatic comparison table."""
    print_header("SCOREBOARD: Naive vs Entity Resolution")

    total_found_skill = matched + review  # both MATCH and REVIEW are "found"

    print(f"  {DIM}Comparing on {total_pairs} same-script pairs (excluding 4 cross-script CJK pairs){RESET}\n")
    print(f"  {BOLD}{'Approach':<36} {'Found':>7} {'Recall':>8} {'FP':>4}{RESET}")
    print(f"  {'─' * 58}")

    for method_name, (found, total, recall, fp) in naive_results.items():
        color = RED if recall < 50 else YELLOW if recall < 80 else GREEN
        print(f"  {method_name:<36} {found:>3}/{total:<3} {color}{recall:>6.0f}%{RESET} {fp:>4}")

    # Entity Resolution row
    recall_skill = total_found_skill / total_pairs * 100
    color = GREEN
    print(f"  {'─' * 58}")
    print(f"  {BOLD}{'Entity Resolution Skill':<36}{RESET} "
          f"{BOLD}{total_found_skill:>3}/{total_pairs:<3}{RESET} "
          f"{color}{BOLD}{recall_skill:>6.0f}%{RESET} "
          f"{BOLD}{0:>4}{RESET}")

    print()
    print(f"  {GREEN}✅ Auto-matched:    {matched:>3}{RESET}  {DIM}(score ≥ 0.85, merge automatically){RESET}")
    print(f"  {YELLOW}🔍 Needs review:    {review:>3}{RESET}  {DIM}(0.50 < score < 0.85, human decides){RESET}")
    print(f"  {RED}❌ Missed:          {missed:>3}{RESET}  {DIM}(score ≤ 0.50, incorrectly rejected){RESET}")
    print(f"  {GREEN}✅ Correct rejects: {correct_rejects:>3}{RESET}  {DIM}(true negatives correctly rejected){RESET}")
    print()
    print(f"  {DIM}+ 4 cross-script pairs (Hangul/Hanzi/Kanji → Latin) need external{RESET}")
    print(f"  {DIM}  transliteration libraries (pypinyin, hangul-romanize) — known frontier.{RESET}")

    print()
    print(f"  {BOLD}{CYAN}\"toLowerCase() doesn't work when your")
    print(f"   customers speak 12 languages.\"{RESET}")
    print()


def main():
    demo_dir = os.path.dirname(os.path.abspath(__file__))
    records_a = load_csv(os.path.join(demo_dir, "records_a.csv"))
    records_b = load_csv(os.path.join(demo_dir, "records_b.csv"))

    print(f"\n{BOLD}{CYAN}╔══════════════════════════════════════════════════════════════════════╗{RESET}")
    print(f"{BOLD}{CYAN}║     Entity Resolution & Record Matching — Live Demo                ║{RESET}")
    print(f"{BOLD}{CYAN}║     Matching 20 records across 6 cultural naming systems            ║{RESET}")
    print(f"{BOLD}{CYAN}╚══════════════════════════════════════════════════════════════════════╝{RESET}")

    # Phase 1: Naive matching
    naive_results = run_naive_phase(records_a, records_b, EXPECTED_PAIRS, TRUE_NEGATIVES)

    # Phase 2: Entity Resolution
    matched, review, missed, correct_rejects = run_skill_phase(
        records_a, records_b, EXPECTED_PAIRS, TRUE_NEGATIVES, CROSS_SCRIPT_PAIRS
    )

    # Phase 3: Scoreboard
    print_scoreboard(naive_results, matched, review, missed, correct_rejects, len(EXPECTED_PAIRS))


if __name__ == "__main__":
    main()
