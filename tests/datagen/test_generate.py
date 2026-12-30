import csv
import os
import subprocess
import sys
from pathlib import Path

import pytest

from spec_contract_pipeline_dev.datagen import (
    CategoryField,
    Definition,
    DefinitionError,
    IdentifierField,
    TextField,
    generate,
)

DEFINITION = Definition(
    [
        IdentifierField("order_id", pattern="ORD-###"),
        TextField("customer", kind="name"),
        CategoryField("note", {'a,"b"\né': 1}),
    ]
)


def read(path: Path) -> list[list[str]]:
    """Read a CSV file into rows."""
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.reader(handle))


def test_header_and_rows_follow_the_definition(tmp_path: Path) -> None:
    """The file has the defined columns and rows."""
    generate(DEFINITION, 5, tmp_path / "a.csv", seed=1)

    header, *rows = read(tmp_path / "a.csv")

    assert header == ["order_id", "customer", "note"], (
        "The header must follow the field order."
    )
    assert [row[0] for row in rows] == [f"ORD-00{number}" for number in range(1, 6)], (
        "Identifiers must be numbered in row order."
    )


def test_zero_rows_writes_only_the_header(tmp_path: Path) -> None:
    """Zero rows still gives a header."""
    generate(DEFINITION, 0, tmp_path / "a.csv", seed=1)

    assert read(tmp_path / "a.csv") == [["order_id", "customer", "note"]], (
        "An empty file must still have its header."
    )


def test_quotes_line_breaks_and_unicode_survive(tmp_path: Path) -> None:
    """Awkward text round-trips through CSV."""
    generate(DEFINITION, 2, tmp_path / "a.csv", seed=1)

    assert [row[2] for row in read(tmp_path / "a.csv")[1:]] == ['a,"b"\né'] * 2, (
        "Special characters must survive."
    )
    assert (
        (tmp_path / "a.csv").read_bytes().startswith(b"order_id,customer,note\r\n")
    ), "The file must be UTF-8 with CRLF line endings."


def test_result_reports_path_seed_and_rows(tmp_path: Path) -> None:
    """The result describes the run."""
    result = generate(DEFINITION, 2, str(tmp_path / "a.csv"), seed=9)

    assert (result.path, result.seed, result.rows) == (tmp_path / "a.csv", 9, 2), (
        "The result must describe the run."
    )
    assert len(read(result.path)) == 1 + result.rows, (
        "The reported row count must match the file."
    )


def test_same_seed_gives_identical_files_in_separate_processes(
    tmp_path: Path,
) -> None:
    """Output does not depend on the process."""
    code = (
        "import sys\n"
        "from spec_contract_pipeline_dev.datagen import BooleanField, Definition\n"
        "from spec_contract_pipeline_dev.datagen import TextField, generate\n"
        "fields = [TextField(kind, kind=kind) for kind in ('name', 'email')]\n"
        "fields.append(BooleanField('paid'))\n"
        "generate(Definition(fields), 50, sys.argv[1], seed=42)\n"
    )
    outputs = []
    for hash_seed in ("1", "2"):
        path = tmp_path / f"{hash_seed}.csv"
        subprocess.run(
            [sys.executable, "-c", code, str(path)],
            env={**os.environ, "PYTHONHASHSEED": hash_seed},
            check=True,
        )
        outputs.append(path.read_bytes())

    assert outputs[0] == outputs[1], "Separate processes must write the same file."
    assert outputs[0].count(b"\r\n") == 51, "Every row must be written."


@pytest.mark.parametrize(
    ("rows", "id_start", "message"),
    [
        (-1, 1, "rows"),
        (1.5, 1, "rows"),
        (1, -1, "id_start"),
        (1_000, 1, "order_id.*pattern"),
        (1, 1_000, "order_id.*pattern"),
    ],
)
def test_invalid_arguments_write_nothing(
    tmp_path: Path, rows: int, id_start: int, message: str
) -> None:
    """Bad arguments fail before touching disk."""
    out = tmp_path / "new" / "a.csv"

    with pytest.raises(DefinitionError, match=message):
        generate(DEFINITION, rows, out, seed=1, id_start=id_start)

    assert not out.parent.exists(), "A rejected run must not create folders."


def test_pattern_may_be_filled_completely(tmp_path: Path) -> None:
    """The last number a pattern holds is usable."""
    generate(DEFINITION, 999, tmp_path / "a.csv", seed=1)

    assert read(tmp_path / "a.csv")[-1][0] == "ORD-999", (
        "The pattern must be usable up to its capacity."
    )


def test_missing_folders_are_created_and_files_replaced(tmp_path: Path) -> None:
    """Writing creates folders and overwrites."""
    out = tmp_path / "a" / "b" / "c.csv"

    generate(DEFINITION, 3, out, seed=1)
    generate(DEFINITION, 1, out, seed=1)

    assert len(read(out)) == 2, "The second run must replace the file."
    assert list(out.parent.iterdir()) == [out], "No temporary file may remain."


def test_failed_write_leaves_no_partial_file(tmp_path: Path) -> None:
    """A failed write cleans up after itself."""
    out = tmp_path / "taken"
    out.mkdir()

    with pytest.raises(OSError):
        generate(DEFINITION, 1, out, seed=1)

    assert list(tmp_path.iterdir()) == [out], (
        "A failed write must leave nothing behind."
    )


def test_unseeded_run_can_be_repeated_from_its_seed(tmp_path: Path) -> None:
    """The reported seed reproduces the run."""
    first = generate(DEFINITION, 20, tmp_path / "a.csv")

    generate(DEFINITION, 20, tmp_path / "b.csv", seed=first.seed)

    assert type(first.seed) is int, "The picked seed must be a plain integer."
    assert first.path.read_bytes() == (tmp_path / "b.csv").read_bytes(), (
        "The reported seed must reproduce the file."
    )


def test_unseeded_runs_differ(tmp_path: Path) -> None:
    """Each unseeded run picks its own seed."""
    first = generate(DEFINITION, 20, tmp_path / "a.csv")
    second = generate(DEFINITION, 20, tmp_path / "b.csv")

    assert first.seed != second.seed, "Unseeded runs must pick different seeds."
    assert first.path.read_bytes() != second.path.read_bytes(), (
        "Unseeded runs must produce different data."
    )
