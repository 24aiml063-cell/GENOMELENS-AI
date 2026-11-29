"""
GenomeLens AI — FASTA parsing and validation utilities
"""
from dataclasses import dataclass
from typing import Optional
import re


@dataclass
class FastaRecord:
    sequence_id: str
    sequence: str
    length: int
    gc_content: float
    nucleotide_counts: dict
    is_valid: bool
    error_message: Optional[str] = None


VALID_NUCLEOTIDES = set("ATGCatgc")


def parse_fasta(content: str) -> FastaRecord:
    """
    Parse a FASTA string and return a FastaRecord.
    Only the first record is processed.
    """
    lines = content.strip().splitlines()

    if not lines:
        return _invalid_record("", "Uploaded file is empty.")

    # Find header line
    header_line = None
    seq_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            if header_line is None:
                header_line = line
        else:
            if header_line is not None:
                seq_lines.append(line)

    if header_line is None:
        return _invalid_record("", "No FASTA header found. Header must start with '>'.")

    # Extract sequence ID (first word after >)
    seq_id = header_line[1:].split()[0] if header_line[1:].split() else "unknown"
    sequence = "".join(seq_lines).upper()

    if not sequence:
        return _invalid_record(seq_id, "Sequence is empty after the header line.")

    # Check for invalid characters
    invalid_chars = set(sequence) - VALID_NUCLEOTIDES
    if invalid_chars:
        bad = ", ".join(sorted(invalid_chars))
        return _invalid_record(
            seq_id,
            f"Invalid nucleotide character(s) detected: {bad}. "
            "Allowed characters are A, T, G and C.",
        )

    counts = _nucleotide_counts(sequence)
    gc = _gc_content(sequence)

    return FastaRecord(
        sequence_id=seq_id,
        sequence=sequence,
        length=len(sequence),
        gc_content=gc,
        nucleotide_counts=counts,
        is_valid=True,
    )


def _invalid_record(seq_id: str, message: str) -> FastaRecord:
    return FastaRecord(
        sequence_id=seq_id,
        sequence="",
        length=0,
        gc_content=0.0,
        nucleotide_counts={},
        is_valid=False,
        error_message=message,
    )


def _nucleotide_counts(sequence: str) -> dict:
    return {
        "A": sequence.count("A"),
        "T": sequence.count("T"),
        "G": sequence.count("G"),
        "C": sequence.count("C"),
    }


def _gc_content(sequence: str) -> float:
    if not sequence:
        return 0.0
    gc = sequence.count("G") + sequence.count("C")
    return round((gc / len(sequence)) * 100, 2)
