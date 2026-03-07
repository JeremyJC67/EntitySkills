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
