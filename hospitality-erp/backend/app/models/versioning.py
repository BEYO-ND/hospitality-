"""Optimistic locking for editable business records."""
from sqlalchemy import Integer, text
from sqlalchemy.orm import Mapped, declared_attr, mapped_column


class VersionedMixin:
    """Adds a ``version`` counter used as SQLAlchemy's version id column.

    Every UPDATE becomes ``UPDATE ... WHERE version = <value loaded>`` and
    increments the counter, so two sessions editing the same row can no longer
    silently overwrite each other: the second flush raises ``StaleDataError``.
    """

    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))

    @declared_attr.directive
    def __mapper_args__(cls) -> dict:
        return {"version_id_col": cls.__table__.c.version}
