import time
from datetime import date
from pathlib import Path

import pytest

from spec_contract_pipeline_dev.datagen import (
    DateField,
    DecimalField,
    Definition,
    IdentifierField,
    Lognormal,
    TextField,
    generate,
)

ROWS = 100_000
LIMIT_SECONDS = 30

# Ten fields, leaning on street addresses, which are the slowest to make.
DEFINITION = Definition(
    [
        IdentifierField("id"),
        TextField("name", kind="name"),
        TextField("email", kind="email"),
        TextField("billing_email", kind="email"),
        TextField("street", kind="street_address"),
        TextField("billing_street", kind="street_address"),
        TextField("shipping_street", kind="street_address"),
        TextField("company", kind="company"),
        DecimalField("amount", Lognormal(40, 0.8), min=0),
        DateField("ordered_on", date(2026, 1, 1), date(2026, 12, 28)),
    ]
)


@pytest.mark.integration
def test_a_hundred_thousand_rows_of_ten_fields_is_fast_enough(tmp_path: Path) -> None:
    """A large file is written within the time limit."""
    started = time.perf_counter()

    generate(DEFINITION, ROWS, tmp_path / "a.csv", seed=1)

    elapsed = time.perf_counter() - started
    with (tmp_path / "a.csv").open(newline="", encoding="utf-8") as handle:
        assert sum(1 for _ in handle) == ROWS + 1, "Every row must be written."
    assert elapsed < LIMIT_SECONDS, "Generation must finish within the limit."
