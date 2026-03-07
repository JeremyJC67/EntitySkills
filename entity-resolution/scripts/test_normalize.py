#!/usr/bin/env python3
"""Tests for normalize.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from normalize import (
    unicode_normalize, case_fold, normalize_whitespace,
    normalize_legal_suffix, transliterate, normalize
)

def test_unicode_normalize_accents():
    assert unicode_normalize("café") == "cafe"
    assert unicode_normalize("naïve") == "naive"

def test_unicode_normalize_passthrough():
    assert unicode_normalize("hello") == "hello"

def test_case_fold():
    assert case_fold("HELLO World") == "hello world"
    assert case_fold("GROßE") == "grosse"

def test_normalize_whitespace():
    assert normalize_whitespace("  hello   world  ") == "hello world"
    assert normalize_whitespace("hello,  world!") == "hello world"

def test_normalize_legal_suffix_ltd():
    assert normalize_legal_suffix("HSBC Holdings Ltd") == "HSBC Holdings"
    assert normalize_legal_suffix("HSBC Holdings Limited") == "HSBC Holdings"
    assert normalize_legal_suffix("HSBC Holdings Co., Ltd.") == "HSBC Holdings"

def test_normalize_legal_suffix_gmbh():
    assert normalize_legal_suffix("Siemens AG") == "Siemens"
    assert normalize_legal_suffix("Bosch GmbH") == "Bosch"

def test_normalize_legal_suffix_plc():
    assert normalize_legal_suffix("Barclays PLC") == "Barclays"
    assert normalize_legal_suffix("Barclays Public Limited Company") == "Barclays"

def test_normalize_legal_suffix_asian():
    assert normalize_legal_suffix("Toyota 株式会社") == "Toyota"
    assert normalize_legal_suffix("Samsung 유한회사") == "Samsung"

def test_normalize_legal_suffix_no_suffix():
    assert normalize_legal_suffix("John Smith") == "John Smith"

def test_normalize_legal_suffix_no_false_positive():
    assert normalize_legal_suffix("STAG") == "STAG"
    assert normalize_legal_suffix("NASA") == "NASA"
    assert normalize_legal_suffix("Bag") == "Bag"

def test_transliterate_ascii():
    assert transliterate("hello") == "hello"

def test_transliterate_latin_extended():
    assert transliterate("José García") == "Jose Garcia"
    assert transliterate("Müller") == "Muller"

def test_normalize_person():
    result = normalize("  José  GARCÍA  López  ", entity_type="person")
    assert result == "jose garcia lopez"

def test_normalize_company():
    result = normalize("HSBC Holdings Public Limited Company", entity_type="company")
    assert result == "hsbc holdings"

def test_normalize_empty():
    assert normalize("") == ""
    assert normalize("   ") == ""

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
