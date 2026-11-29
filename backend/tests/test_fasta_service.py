"""
Tests for backend FASTA validation service.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.fasta_service import validate_sequence


def test_valid_sequence():
    r = validate_sequence("seq1", "ATGCATGC")
    assert r.is_valid is True
    assert r.length == 8
    assert r.gc_content == 50.0
    assert r.nucleotide_counts["A"] == 2


def test_lowercase_accepted():
    r = validate_sequence("seq2", "atgcatgc")
    assert r.is_valid is True
    assert r.sequence == "ATGCATGC"


def test_invalid_characters():
    r = validate_sequence("seq3", "ATGCXYZ")
    assert r.is_valid is False
    assert "X" in r.error_message


def test_empty_sequence():
    r = validate_sequence("seq4", "")
    assert r.is_valid is False
    assert "empty" in r.error_message.lower()


def test_gc_content():
    r = validate_sequence("seq5", "GGCC")
    assert r.gc_content == 100.0


def test_nucleotide_counts():
    r = validate_sequence("seq6", "AAATTTGGGCCC")
    assert r.nucleotide_counts["A"] == 3
    assert r.nucleotide_counts["T"] == 3
    assert r.nucleotide_counts["G"] == 3
    assert r.nucleotide_counts["C"] == 3
