"""Initial CyberRange Africa schema

Revision ID: 001_initial
Revises: 
Create Date: 2026-12-01 18:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('full_name', sa.String(150), nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('role', sa.Enum('student', 'instructor', 'admin', name='userrole'), nullable=False),
        sa.Column('country', sa.String(100), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('xp_points', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_users_email', 'users', ['email'])

    op.create_table(
        'lab_templates',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('slug', sa.String(120), nullable=False, unique=True),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('category', sa.Enum('networking', 'cybersecurity', 'linux', 'cloud', 'soc', name='labcategory'), nullable=False),
        sa.Column('difficulty', sa.String(50), nullable=False),
        sa.Column('docker_image', sa.String(255), nullable=False),
        sa.Column('topology_spec', postgresql.JSON(), nullable=False),
        sa.Column('instructions_md', sa.Text(), nullable=False),
        sa.Column('grading_rubric', postgresql.JSON(), nullable=False),
        sa.Column('ttl_minutes', sa.Integer(), nullable=False, server_default='60'),
        sa.Column('max_points', sa.Integer(), nullable=False, server_default='100'),
        sa.Column('cpu_limit', sa.String(20), nullable=False, server_default='0.5'),
        sa.Column('memory_limit', sa.String(20), nullable=False, server_default='512m'),
        sa.Column('network_isolated', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('is_published', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        'lab_sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('template_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('lab_templates.id'), nullable=False),
        sa.Column('container_id', sa.String(128), nullable=True),
        sa.Column('network_id', sa.String(128), nullable=True),
        sa.Column('auxiliary_containers', postgresql.JSON(), nullable=True),
        sa.Column('status', sa.Enum('provisioning', 'running', 'completed', 'terminated', 'failed', name='sessionstatus'), nullable=False),
        sa.Column('score', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('grading_details', postgresql.JSON(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('last_activity_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('terminated_at', sa.DateTime(), nullable=True),
    )

    op.create_table(
        'badges',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('code', sa.String(80), nullable=False, unique=True),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('description', sa.String(255), nullable=False),
        sa.Column('category', sa.Enum('networking', 'cybersecurity', 'linux', 'cloud', 'soc', name='labcategory'), nullable=True),
        sa.Column('icon', sa.String(64), nullable=False),
    )

    op.create_table(
        'user_badges',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('badge_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('badges.id'), nullable=False),
        sa.Column('awarded_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('user_id', 'badge_id', name='uq_user_badge')
    )

    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('action', sa.String(120), nullable=False),
        sa.Column('resource', sa.String(255), nullable=False),
        sa.Column('ip_address', sa.String(64), nullable=True),
        sa.Column('metadata_json', postgresql.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

def downgrade() -> None:
    op.drop_table('audit_logs')
    op.drop_table('user_badges')
    op.drop_table('badges')
    op.drop_table('lab_sessions')
    op.drop_table('lab_templates')
    op.drop_table('users')