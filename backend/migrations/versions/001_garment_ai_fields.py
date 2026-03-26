"""add garment ai analysis fields

Revision ID: 001_garment_ai_fields
Revises:
Create Date: 2026-03-14
"""
from alembic import op
import sqlalchemy as sa


revision = '001_garment_ai_fields'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('garments', sa.Column('color', sa.String(50), nullable=True))
    op.add_column('garments', sa.Column('style', sa.String(50), nullable=True))
    op.add_column('garments', sa.Column('material', sa.String(50), nullable=True))
    op.add_column('garments', sa.Column('features', sa.Text(), nullable=True))
    op.add_column('garments', sa.Column('ai_metadata', sa.JSON(), nullable=True))
    op.add_column('garments', sa.Column('embedding_id', sa.String(100), nullable=True))
    op.add_column('garments', sa.Column('analyzed_at', sa.DateTime(), nullable=True))


def downgrade():
    op.drop_column('garments', 'analyzed_at')
    op.drop_column('garments', 'embedding_id')
    op.drop_column('garments', 'ai_metadata')
    op.drop_column('garments', 'features')
    op.drop_column('garments', 'material')
    op.drop_column('garments', 'style')
    op.drop_column('garments', 'color')
