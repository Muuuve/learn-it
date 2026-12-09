from enum import Enum as PyEnum
from typing import TypeVar

from sqlalchemy import Enum as SAEnum

E = TypeVar("E", bound=PyEnum)


def str_enum(enum_cls: type[E], name: str) -> SAEnum:
    """PostgreSQL enum that stores enum *values* (e.g. admin), not names (ADMIN)."""
    return SAEnum(
        enum_cls,
        name=name,
        values_callable=lambda members: [item.value for item in members],
    )
