import os
import subprocess
import sys

import pytest

from spec_contract_pipeline_dev.datagen.streams import stream


def draw(seed: int, field: str, purpose: str) -> list[float]:
    rng = stream(seed, field, purpose)
    return [rng.random() for _ in range(5)]


@pytest.mark.parametrize("hash_seed", ["1", "2"])
def test_stream_repeats_across_processes(hash_seed: str) -> None:
    code = (
        "from spec_contract_pipeline_dev.datagen.streams import stream\n"
        "rng = stream(42, 'amount', 'value')\n"
        "print([rng.random() for _ in range(5)])"
    )
    output = subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ, "PYTHONHASHSEED": hash_seed},
        capture_output=True,
        text=True,
        check=True,
    ).stdout

    assert output.strip() == str(draw(42, "amount", "value"))


@pytest.mark.parametrize(
    "other",
    [(43, "amount", "value"), (42, "price", "value"), (42, "amount", "faker")],
)
def test_stream_differs_when_any_input_differs(other: tuple[int, str, str]) -> None:
    assert draw(*other) != draw(42, "amount", "value")


def test_stream_keeps_field_and_purpose_apart() -> None:
    assert draw(42, "a:b", "c") != draw(42, "a", "b:c")
