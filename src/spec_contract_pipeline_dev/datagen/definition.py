"""The list of fields in a file, built in code or read from TOML."""

import tomllib
from collections.abc import Sequence
from dataclasses import MISSING, dataclass, fields
from pathlib import Path

from .distributions import Distribution, Lognormal, Normal, Uniform
from .errors import DefinitionError
from .fields import FIELD_CLASSES, Field

_DISTRIBUTIONS = {"uniform": Uniform, "normal": Normal, "lognormal": Lognormal}


@dataclass(frozen=True)
class Definition:
    fields: Sequence[Field]

    def __post_init__(self) -> None:
        """Freeze the field list and check it."""
        # Copy so that later changes to the caller's list cannot bypass the checks.
        object.__setattr__(self, "fields", tuple(self.fields))
        if not self.fields:
            raise DefinitionError("fields: at least one field is required")
        seen: set[str] = set()
        for field in self.fields:
            if field.name in seen:
                raise DefinitionError(f"field '{field.name}' is defined more than once")
            seen.add(field.name)


def _distribution(name: object, table: object) -> Distribution:
    """Build a distribution from its TOML table.

    Args:
        name: Name of the field that owns it
        table: The parsed TOML value

    Returns:
        The distribution
    """
    where = f"field '{name}': distribution"
    if not isinstance(table, dict):
        raise DefinitionError(f"{where} must be a table")

    parameters = dict(table)
    kind = parameters.pop("kind", None)
    if not isinstance(kind, str) or kind not in _DISTRIBUTIONS:
        raise DefinitionError(f"{where} has unknown kind '{kind}'")

    cls = _DISTRIBUTIONS[kind]
    expected = {parameter.name for parameter in fields(cls)}
    if wrong := sorted(expected ^ parameters.keys()):
        raise DefinitionError(f"{where} has missing or unknown keys: {wrong}")
    return cls(**parameters)


def _field(table: object) -> Field:
    """Build a field from its TOML table.

    Args:
        table: The parsed TOML value

    Returns:
        The field
    """
    if not isinstance(table, dict):
        raise DefinitionError("fields must be a list of tables")

    settings = dict(table)
    name = settings.get("name", "")
    where = f"field '{name}'"
    type_name = settings.pop("type", None)
    if not isinstance(type_name, str) or type_name not in FIELD_CLASSES:
        raise DefinitionError(
            f"{where}: unknown type '{type_name}' "
            f"(expected one of {', '.join(FIELD_CLASSES)})"
        )

    cls = FIELD_CLASSES[type_name]
    accepted = {item.name: item for item in fields(cls)}
    if unknown := sorted(settings.keys() - accepted.keys()):
        raise DefinitionError(f"{where}: unknown keys for type {type_name}: {unknown}")
    required = {key for key, item in accepted.items() if item.default is MISSING}
    if missing := sorted(required - settings.keys()):
        raise DefinitionError(f"{where}: missing keys for type {type_name}: {missing}")

    if "distribution" in settings:
        settings["distribution"] = _distribution(name, settings["distribution"])
    return cls(**settings)


def load_definition(path: str | Path) -> Definition:
    """Read a definition from a TOML file.

    Args:
        path: The TOML file

    Returns:
        The checked definition
    """
    try:
        with Path(path).open("rb") as handle:
            document = tomllib.load(handle)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise DefinitionError(f"{path} is not valid TOML: {error}") from error

    if unknown := sorted(document.keys() - {"fields"}):
        raise DefinitionError(f"unknown keys {unknown}")
    tables = document.get("fields", [])
    if not isinstance(tables, list):
        raise DefinitionError("fields must be a list of tables")
    return Definition([_field(table) for table in tables])
