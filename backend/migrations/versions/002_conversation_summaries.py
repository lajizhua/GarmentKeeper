"""add conversation_summaries table

Revision ID: 002_conversation_summaries
Revises: 001_garment_ai_fields
Create Date: 2026-03-14
"""
from alembic import op
import sqlalchemy as sa


revision = '002_conversation_summaries'
down_revision = '001_garment_ai_fields'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'conversation_summaries',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('conversation_id', sa.Integer(), nullable=False),
        sa.Column('summary_text', sa.Text(), nullable=False),
        sa.Column('summarized_up_to_message_id', sa.Integer(), nullable=False),
        sa.Column('message_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('token_count', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id']),
        sa.ForeignKeyConstraint(['summarized_up_to_message_id'], ['messages.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_summary_conversation', 'conversation_summaries', ['conversation_id', 'created_at'])


def downgrade():
    op.drop_index('idx_summary_conversation', table_name='conversation_summaries')
    op.drop_table('conversation_summaries')
