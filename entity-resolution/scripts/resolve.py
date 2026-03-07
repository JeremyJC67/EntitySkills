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
from similarity import composite_score, soundex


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
    Methods:
        'first3'  — first 3 chars of normalized name
        'soundex' — soundex code of the first token
    Returns: dict mapping blocking_key -> list of (index, record)
    """
    blocks = defaultdict(list)
    for i, record in enumerate(records):
        value = record.get(field, "")
        normalized = normalize(value, entity_type="person").lower()
        if method == "soundex":
            first_token = normalized.split()[0] if normalized.split() else ""
            key = soundex(first_token) if first_token else ""
        else:  # first3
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

    results = []
    seen_pairs = set()

    # Use multiple blocking strategies (first3 + soundex) for better recall
    for method in ("first3", "soundex"):
        blocks_a = build_blocking_keys(records_a, field=name_field, method=method)
        blocks_b = build_blocking_keys(records_b, field=name_field, method=method)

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
