"""
Pydantic schemas for sequence input and metadata.
Mirrors the FastaRecord fields from frontend/utils/fasta_utils.py.
"""
from pydantic import BaseModel, field_validator
from typing import Optional


class AnalyzeRequest(BaseModel):
    sequence_id: str
    sequence: str

    @field_validator("sequence")
    @classmethod
    def sequence_must_be_valid_dna(cls, v: str) -> str:
        cleaned = v.strip().upper()
        invalid = set(cleaned) - set("ATGC")
        if invalid:
            raise ValueError(
                f"Invalid nucleotide character(s): {', '.join(sorted(invalid))}. "
                "Allowed: A, T, G, C."
            )
        if not cleaned:
            raise ValueError("Sequence must not be empty.")
        return cleaned


class NucleotideCounts(BaseModel):
    A: int
    T: int
    G: int
    C: int


class SequenceMetadata(BaseModel):
    length: int
    gc_content: float
    nucleotide_counts: NucleotideCounts
