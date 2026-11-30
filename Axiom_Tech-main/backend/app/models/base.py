"""Abstract base mixin providing the columns every table shares.

Uses dialect-agnostic types so the app works with both PostgreSQL and SQLite
(SQLite is used for local dev and tests without a DB server).
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

# ---------------------------------------------------------------------------
# Dialect-agnostic UUID column type
# ---------------------------------------------------------------------------
# SQLAlchemy's native Uuid type renders as UUID on PostgreSQL and CHAR(32) on
# SQLite — no dialect import required.
try:
    from sqlalchemy import Uuid as _UuidType  # SQLAlchemy ≥ 2.0
    _uuid_col = lambda **kw: mapped_column(_UuidType(as_uuid=True, native_uuid=True), **kw)  # noqa: E731
except ImportError:  # pragma: no cover
    from sqlalchemy.dialects.postgresql import UUID as _PgUUID
    _uuid_col = lambda **kw: mapped_column(_PgUUID(as_uuid=True), **kw)  # noqa: E731


class TimestampMixin:
    """created_at / updated_at columns with server-side defaults."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UUIDPrimaryKeyMixin:
    """UUID v4 primary key; generated in Python so SQLite works without gen_random_uuid()."""

    id: Mapped[uuid.UUID] = _uuid_col(
        primary_key=True,
        default=uuid.uuid4,
        # server_default removed — Python-side default works on all dialects.
    )
