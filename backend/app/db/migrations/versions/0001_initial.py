"""Initial schema — sequences, analyses, predictions, similarity_results

Revision ID: 0001
Revises: 
Create Date: 2026-11-29 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # sequences
    op.create_table(
        'sequences',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('sequence_id', sa.String(255), nullable=False),
        sa.Column('sequence', sa.Text(), nullable=False),
        sa.Column('length', sa.Integer(), nullable=False),
        sa.Column('gc_content', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_sequences_sequence_id', 'sequences', ['sequence_id'], unique=True)

    # analyses
    op.create_table(
        'analyses',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('sequence_id', sa.String(255), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('processing_time', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_analyses_sequence_id', 'analyses', ['sequence_id'], unique=False)

    # predictions
    op.create_table(
        'predictions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('analysis_id', sa.String(36), nullable=False),
        sa.Column('prediction_type', sa.String(50), nullable=False),
        sa.Column('label', sa.String(255), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('model_version', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_predictions_analysis_id', 'predictions', ['analysis_id'], unique=False)

    # similarity_results
    op.create_table(
        'similarity_results',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('analysis_id', sa.String(36), nullable=False),
        sa.Column('matched_sequence_id', sa.String(255), nullable=False),
        sa.Column('similarity_score', sa.Float(), nullable=False),
        sa.Column('rank', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_similarity_results_analysis_id', 'similarity_results', ['analysis_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_similarity_results_analysis_id', table_name='similarity_results')
    op.drop_table('similarity_results')
    op.drop_index('ix_predictions_analysis_id', table_name='predictions')
    op.drop_table('predictions')
    op.drop_index('ix_analyses_sequence_id', table_name='analyses')
    op.drop_table('analyses')
    op.drop_index('ix_sequences_sequence_id', table_name='sequences')
    op.drop_table('sequences')
