"""
Phase 8 tests — database models and persistence.
Uses SQLite in-memory so no PostgreSQL required for CI/tests.
"""
import sys, os, uuid
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.database import Base
import app.models  # noqa — registers all models


TEST_DB_URL = "sqlite:///:memory:"


@pytest.fixture(scope="module")
def db():
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(engine)


def _uid():
    return str(uuid.uuid4())


class TestSequenceModel:

    def test_insert_and_retrieve(self, db):
        from app.models.sequences import Sequence
        seq = Sequence(sequence_id="test_001", sequence="ATGC", length=4, gc_content=50.0)
        db.add(seq); db.commit()
        found = db.query(Sequence).filter_by(sequence_id="test_001").first()
        assert found is not None
        assert found.length == 4
        assert found.gc_content == 50.0

    def test_unique_sequence_id(self, db):
        from app.models.sequences import Sequence
        from sqlalchemy.exc import IntegrityError
        db.add(Sequence(sequence_id="dup_001", sequence="ATGC", length=4, gc_content=50.0))
        db.commit()
        db.add(Sequence(sequence_id="dup_001", sequence="TTTT", length=4, gc_content=0.0))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


class TestAnalysisModel:

    def test_insert(self, db):
        from app.models.analyses import Analysis
        aid = _uid()
        db.add(Analysis(id=aid, sequence_id="seq_001", status="success", processing_time=0.5))
        db.commit()
        found = db.query(Analysis).filter_by(id=aid).first()
        assert found.status == "success"
        assert found.processing_time == 0.5


class TestPredictionModel:

    def test_insert_gene_family(self, db):
        from app.models.predictions import Prediction
        pid = _uid()
        db.add(Prediction(
            id=pid, analysis_id=_uid(),
            prediction_type="gene_family", label="Kinase",
            confidence=0.91, model_version="1.0",
        ))
        db.commit()
        found = db.query(Prediction).filter_by(id=pid).first()
        assert found.label == "Kinase"
        assert found.confidence == 0.91

    def test_insert_amr(self, db):
        from app.models.predictions import Prediction
        pid = _uid()
        db.add(Prediction(
            id=pid, analysis_id=_uid(),
            prediction_type="amr", label="Beta-lactamase",
            confidence=0.87, model_version="1.0",
        ))
        db.commit()
        found = db.query(Prediction).filter_by(id=pid).first()
        assert found.prediction_type == "amr"


class TestSimilarityResultModel:

    def test_insert(self, db):
        from app.models.similarity_results import SimilarityResult
        sid = _uid()
        db.add(SimilarityResult(
            id=sid, analysis_id=_uid(),
            matched_sequence_id="REF001", similarity_score=0.95, rank=1,
        ))
        db.commit()
        found = db.query(SimilarityResult).filter_by(id=sid).first()
        assert found.similarity_score == 0.95
        assert found.rank == 1


class TestStatsQuery:

    def test_counts_after_insert(self, db):
        from app.models.sequences import Sequence
        from app.models.analyses import Analysis
        from app.models.predictions import Prediction

        db.add(Sequence(sequence_id="stats_seq", sequence="ATGC", length=4, gc_content=50.0))
        aid = _uid()
        db.add(Analysis(id=aid, sequence_id="stats_seq", status="success", processing_time=0.1))
        db.add(Prediction(analysis_id=aid, prediction_type="gene_family", label="Kinase", confidence=0.9))
        db.add(Prediction(analysis_id=aid, prediction_type="amr",         label="Beta-lactamase", confidence=0.8))
        db.commit()

        gf_count  = db.query(Prediction).filter(Prediction.prediction_type == "gene_family").count()
        amr_count = db.query(Prediction).filter(Prediction.prediction_type == "amr").count()
        assert gf_count  >= 1
        assert amr_count >= 1
