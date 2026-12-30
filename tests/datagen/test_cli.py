import re
import subprocess
import sys
from pathlib import Path

import pytest

from spec_contract_pipeline_dev.datagen import generate, load_definition

TOML = """
[[fields]]
name = "order_id"
type = "identifier"

[[fields]]
name = "customer"
type = "text"
kind = "name"
"""


def fakecsv(cwd: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    """Run the command line in a folder."""
    return subprocess.run(
        [sys.executable, "-m", "spec_contract_pipeline_dev.datagen", *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """A folder holding a definition file."""
    (tmp_path / "d.toml").write_text(TOML, encoding="utf-8")
    return tmp_path


def test_success_prints_the_seed_and_path(folder: Path) -> None:
    """A successful run reports the seed and path."""
    result = fakecsv(folder, "d.toml", "--rows", "3", "--out", "a.csv", "--seed", "7")

    assert result.returncode == 0, "A successful run must exit 0."
    assert "seed: 7" in result.stdout, "The seed must be reported."
    assert "a.csv" in result.stdout, "The output path must be reported."


def test_output_matches_the_python_api(folder: Path) -> None:
    """The command line and the API write the same file."""
    fakecsv(
        folder, "d.toml", "--rows", "20", "--out", "a.csv", "--seed", "7",
        "--id-start", "100",
    )  # fmt: skip
    definition = load_definition(folder / "d.toml")
    generate(definition, 20, folder / "b.csv", seed=7, id_start=100)

    assert (folder / "a.csv").read_bytes() == (folder / "b.csv").read_bytes(), (
        "The command line must match the API."
    )
    assert (folder / "a.csv").read_text().splitlines()[1].startswith("100,"), (
        "Identifiers must start at --id-start."
    )


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["missing.toml", "--rows", "1", "--out", "a.csv", "--seed", "1"], "missing"),
        (["bad.toml", "--rows", "1", "--out", "a.csv", "--seed", "1"], "amount"),
        (["d.toml", "--rows", "-1", "--out", "a.csv", "--seed", "1"], "rows"),
        (["d.toml", "--out", "a.csv", "--seed", "1"], "--rows"),
    ],
)
def test_usage_and_definition_errors_exit_2(
    folder: Path, arguments: list[str], message: str
) -> None:
    """Bad input exits 2 without a traceback or a file."""
    (folder / "bad.toml").write_text('[[fields]]\nname = "amount"\ntype = "money"\n')

    result = fakecsv(folder, *arguments)

    assert result.returncode == 2, "Bad input must exit 2."
    assert message in result.stderr, "The error must name the cause."
    assert "Traceback" not in result.stderr, "Users must not see a traceback."
    assert not (folder / "a.csv").exists(), "A failed run must not write a file."


def test_unwritable_output_exits_1(folder: Path) -> None:
    """A write failure exits 1 without a traceback."""
    (folder / "taken").mkdir()

    result = fakecsv(folder, "d.toml", "--rows", "1", "--out", "taken", "--seed", "1")

    assert result.returncode == 1, "A write failure must exit 1."
    assert "taken" in result.stderr, "The error must name the output."
    assert "Traceback" not in result.stderr, "Users must not see a traceback."


def test_unseeded_run_prints_a_seed_that_repeats_it(folder: Path) -> None:
    """The printed seed reproduces the file."""
    first = fakecsv(folder, "d.toml", "--rows", "20", "--out", "a.csv")

    assert first.returncode == 0, f"An unseeded run must succeed. {first.stderr}"
    seed = re.search(r"^seed: (\d+)$", first.stdout, re.MULTILINE).group(1)
    fakecsv(folder, "d.toml", "--rows", "20", "--out", "b.csv", "--seed", seed)
    assert (folder / "a.csv").read_bytes() == (folder / "b.csv").read_bytes(), (
        "The printed seed must reproduce the file."
    )
