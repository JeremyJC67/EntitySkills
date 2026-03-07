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
    score, decision = _match("Garcia Lopez", "Lopez Garcia", t_low=0.45)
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
