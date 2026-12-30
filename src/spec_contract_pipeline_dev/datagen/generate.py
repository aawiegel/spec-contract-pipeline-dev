"""Validate a definition and arguments, then write the CSV file."""

import csv
import secrets
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .definition import Definition
from .errors import DefinitionError


@dataclass(frozen=True)
class Result:
    path: Path
    seed: int
    rows: int


def generate(
    definition: Definition,
    rows: int,
    out: str | Path,
    *,
    seed: int | None = None,
    id_start: int = 1,
) -> Result:
    """Write a CSV file of clean data and return what was used to make it.

    Without a seed one is picked, and the result carries it so the run can be repeated.

    Args:
        definition: The fields to write
        rows: How many data rows
        out: The file to write
        seed: Seed for a repeatable run
        id_start: First identifier number

    Returns:
        The path, seed and row count
    """
    if seed is None:
        seed = secrets.randbits(32)
    _check_arguments(definition, rows, seed, id_start)

    columns = [field.column(rows, seed, id_start) for field in definition.fields]
    header = [field.name for field in definition.fields]

    path = Path(out)
    _write(path, header, zip(*columns, strict=True))
    return Result(path, seed, rows)


def _check_arguments(
    definition: Definition, rows: int, seed: int, id_start: int
) -> None:
    """Reject bad arguments before anything is written.

    Args:
        definition: The fields to write
        rows: How many data rows
        seed: Seed for the run
        id_start: First identifier number
    """
    for name, value in (("rows", rows), ("id_start", id_start)):
        if type(value) is not int or value < 0:
            raise DefinitionError(f"{name} must be a whole number of 0 or more")
    if type(seed) is not int:
        raise DefinitionError("seed must be a whole number")
    for field in definition.fields:
        field.check_request(rows, id_start)


def _write(path: Path, header: Sequence[str], rows: zip) -> None:
    """Write beside the target and rename, so a failure leaves no partial file.

    Args:
        path: The target file
        header: Column names
        rows: The data rows
    """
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
