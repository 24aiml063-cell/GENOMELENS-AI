"""
GenomeLens AI — FASTA validation service (backend).
Logic mirrors frontend/utils/fasta_utils.py so both sides agree.
"""
from dataclasses import dataclass
from typing import Optional
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

VALID_NUCLEOTIDES = set("ATGC")


@dataclass
class SequenceRecord:
    sequence_id: str
    sequence: str
    length: int
    gc_content: float
    nucleotide_counts: dict
    is_valid: bool
    error_message: Optional[str] = None


def validate_sequence(sequence_id: str, sequence: str) -> SequenceRecord:
    """
    Validate a raw DNA string and return a SequenceRecord.
    sequence must already be uppercase (caller's responsibility).
    """
    seq = sequence.strip().upper()

    if not seq:
        return _invalid(sequence_id, "Sequence is empty.")

    if len(seq) > settings.MAX_SEQUENCE_LENGTH:
        return _invalid(
            sequence_id,
            f"Sequence length {len(seq):,} exceeds maximum allowed "
            f"{settings.MAX_SEQUENCE_LENGTH:,} bp.",
        )

    invalid_chars = set(seq) - VALID_NUCLEOTIDES
    if invalid_chars:
        bad = ", ".join(sorted(invalid_chars))
        return _invalid(
            sequence_id,
            f"Invalid nucleotide character(s): {bad}. Allowed: A, T, G, C.",
        )

    counts = {
        "A": seq.count("A"),
        "T": seq.count("T"),
        "G": seq.count("G"),
        "C": seq.count("C"),
    }
    gc = round((counts["G"] + counts["C"]) / len(seq) * 100, 2)

    logger.info("Validated sequence '%s' length=%d gc=%.1f%%", sequence_id, len(seq), gc)
    return SequenceRecord(
        sequence_id=sequence_id,
        sequence=seq,
        length=len(seq),
        gc_content=gc,
        nucleotide_counts=counts,
        is_valid=True,
    )


def _invalid(seq_id: str, msg: str) -> SequenceRecord:
    logger.warning("Validation failed for '%s': %s", seq_id, msg)
    return SequenceRecord(
        sequence_id=seq_id,
        sequence="",
        length=0,
        gc_content=0.0,
        nucleotide_counts={},
        is_valid=False,
        error_message=msg,
    )
