"""Initial empty migration baseline for Alembic."""

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Domain schema migrations begin in P2."""


def downgrade() -> None:
    """No schema to downgrade in P1 baseline."""
