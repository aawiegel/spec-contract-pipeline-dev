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
    return subprocess.run(
        [sys.executable, "-m", "spec_contract_pipeline_dev.datagen", *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    (tmp_path / "d.toml").write_text(TOML, encoding="utf-8")
    return tmp_path


def test_success_prints_the_seed_and_path(folder: Path) -> None:
    result = fakecsv(folder, "d.toml", "--rows", "3", "--out", "a.csv", "--seed", "7")

    assert result.returncode == 0
    assert "seed: 7" in result.stdout
    assert "a.csv" in result.stdout


def test_output_matches_the_python_api(folder: Path) -> None:
    fakecsv(
        folder, "d.toml", "--rows", "20", "--out", "a.csv", "--seed", "7",
        "--id-start", "100",
    )  # fmt: skip
    definition = load_definition(folder / "d.toml")
    generate(definition, 20, folder / "b.csv", seed=7, id_start=100)

    assert (folder / "a.csv").read_bytes() == (folder / "b.csv").read_bytes()
    assert (folder / "a.csv").read_text().splitlines()[1].startswith("100,")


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
    (folder / "bad.toml").write_text('[[fields]]\nname = "amount"\ntype = "money"\n')

    result = fakecsv(folder, *arguments)

    assert result.returncode == 2
    assert message in result.stderr
    assert "Traceback" not in result.stderr
    assert not (folder / "a.csv").exists()


def test_unwritable_output_exits_1(folder: Path) -> None:
    (folder / "taken").mkdir()

    result = fakecsv(folder, "d.toml", "--rows", "1", "--out", "taken", "--seed", "1")

    assert result.returncode == 1
    assert "taken" in result.stderr
    assert "Traceback" not in result.stderr


def test_unseeded_run_prints_a_seed_that_repeats_it(folder: Path) -> None:
    first = fakecsv(folder, "d.toml", "--rows", "20", "--out", "a.csv")

    assert first.returncode == 0, first.stderr
    seed = re.search(r"^seed: (\d+)$", first.stdout, re.MULTILINE).group(1)
    fakecsv(folder, "d.toml", "--rows", "20", "--out", "b.csv", "--seed", seed)
    assert (folder / "a.csv").read_bytes() == (folder / "b.csv").read_bytes()
