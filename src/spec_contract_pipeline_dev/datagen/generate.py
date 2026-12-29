"""Validate a definition and arguments, then write the CSV file."""

import csv
import math
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .definition import Definition, DefinitionError, parse_pattern
from .values import column


@dataclass(frozen=True)
class Result:
    path: Path
    seed: int
    rows: int


def generate(
    definition: Definition, rows: int, out: str | Path, *, seed: int, id_start: int = 1
) -> Result:
    """Write a CSV file of clean data and return what was used to make it."""
    _check_arguments(definition, rows, seed, id_start)
    columns = [column(field, rows, seed, id_start) for field in definition.fields]
    header = [field.name for field in definition.fields]
    path = Path(out)
    _write(path, header, zip(*columns, strict=True))
    return Result(path, seed, rows)


def _check_arguments(
    definition: Definition, rows: int, seed: int, id_start: int
) -> None:
    for name, value in (("rows", rows), ("id_start", id_start)):
        if type(value) is not int or value < 0:
            raise DefinitionError(f"{name} must be a whole number of 0 or more")
    if type(seed) is not int:
        raise DefinitionError("seed must be a whole number")
    for field in definition.fields:
        if field.type != "identifier" or field.pattern is None or rows == 0:
            continue
        capacity = math.prod(
            len(alphabet) for alphabet, _ in parse_pattern(field.pattern) if alphabet
        )
        if id_start + rows - 1 >= capacity:
            raise DefinitionError(
                f"field '{field.name}': pattern '{field.pattern}' holds numbers below "
                f"{capacity}, but the last one needed is {id_start + rows - 1}"
            )


def _write(path: Path, header: Sequence[str], rows: zip) -> None:
    """Write beside the target and rename, so a failure leaves no partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("x", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(rows)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
