import os
import subprocess
import sys

import pytest

from spec_contract_pipeline_dev.datagen.streams import stream


def draw(seed: int, field: str, purpose: str) -> list[float]:
    """Take five values from a stream."""
    rng = stream(seed, field, purpose)
    return [rng.random() for _ in range(5)]


@pytest.mark.parametrize("hash_seed", ["1", "2"])
def test_stream_repeats_across_processes(hash_seed: str) -> None:
    """A stream does not depend on the process."""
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

    assert output.strip() == str(draw(42, "amount", "value")), (
        "A stream must repeat in any process."
    )


@pytest.mark.parametrize(
    "other",
    [(43, "amount", "value"), (42, "price", "value"), (42, "amount", "faker")],
)
def test_stream_differs_when_any_input_differs(other: tuple[int, str, str]) -> None:
    """Seed, field and purpose all matter."""
    assert draw(*other) != draw(42, "amount", "value"), (
        "Changing any input must change the stream."
    )


def test_stream_keeps_field_and_purpose_apart() -> None:
    """Field and purpose cannot run together."""
    assert draw(42, "a:b", "c") != draw(42, "a", "b:c"), (
        "Field and purpose must be hashed separately."
    )
