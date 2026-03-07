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
