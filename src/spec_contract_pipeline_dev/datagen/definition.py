"""What a generated file contains, checked as soon as it is built."""

from collections.abc import Sequence
from dataclasses import dataclass

FIELD_TYPES = (
    "integer",
    "decimal",
    "text",
    "category",
    "date",
    "datetime",
    "boolean",
    "identifier",
)


class DefinitionError(ValueError):
    """An invalid definition or argument. The message names what is wrong."""


@dataclass(frozen=True)
class Field:
    name: str
    type: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise DefinitionError("field name must not be empty")
        if self.type not in FIELD_TYPES:
            raise DefinitionError(
                f"field '{self.name}': unknown type '{self.type}' "
                f"(expected one of {', '.join(FIELD_TYPES)})"
            )


@dataclass(frozen=True)
class Definition:
    fields: Sequence[Field]

    def __post_init__(self) -> None:
        # Copy so that later changes to the caller's list cannot bypass the checks.
        object.__setattr__(self, "fields", tuple(self.fields))
        if not self.fields:
            raise DefinitionError("fields: at least one field is required")
        seen: set[str] = set()
        for field in self.fields:
            if field.name in seen:
                raise DefinitionError(f"field '{field.name}' is defined more than once")
            seen.add(field.name)
