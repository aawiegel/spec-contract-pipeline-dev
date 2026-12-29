import os
import re
import statistics
import subprocess
import sys
from collections import Counter
from datetime import date, datetime

import pytest

from spec_contract_pipeline_dev.datagen.definition import (
    Field,
    Lognormal,
    Normal,
    Uniform,
)
from spec_contract_pipeline_dev.datagen.values import column, stream


def draw(seed: int, field: str, purpose: str) -> list[float]:
    rng = stream(seed, field, purpose)
    return [rng.random() for _ in range(5)]


@pytest.mark.parametrize("hash_seed", ["1", "2"])
def test_stream_repeats_across_processes(hash_seed: str) -> None:
    code = (
        "from spec_contract_pipeline_dev.datagen.values import stream\n"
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


def number_field(distribution: object, **settings: object) -> Field:
    settings.setdefault("type", "decimal")
    return Field("x", distribution=distribution, **settings)


def numbers(field: Field, rows: int = 20_000) -> list[float]:
    return [float(value) for value in column(field, rows, seed=1)]


def test_column_has_one_value_per_row() -> None:
    values = column(Field("flag", "boolean"), 7, seed=1)

    assert len(values) == 7
    assert set(values) <= {"true", "false"}


def test_integer_uniform_covers_both_ends_evenly() -> None:
    field = number_field(Uniform(1, 6), type="integer")

    counts = Counter(column(field, 60_000, seed=1))

    assert sorted(counts) == ["1", "2", "3", "4", "5", "6"]
    assert all(9_500 < count < 10_500 for count in counts.values())


def test_normal_has_the_requested_mean_and_spread() -> None:
    values = numbers(number_field(Normal(100, 15)))

    assert statistics.mean(values) == pytest.approx(100, abs=0.5)
    assert statistics.stdev(values) == pytest.approx(15, abs=0.5)


def test_lognormal_is_skewed_around_its_median() -> None:
    values = numbers(number_field(Lognormal(40, 0.8)))

    assert statistics.median(values) == pytest.approx(40, rel=0.03)
    assert statistics.mean(values) > 1.2 * statistics.median(values)


@pytest.mark.parametrize(("decimals", "form"), [(2, r"\d+\.\d\d"), (0, r"\d+")])
def test_decimal_values_have_the_requested_places(decimals: int, form: str) -> None:
    field = number_field(Uniform(0, 10), decimals=decimals)

    assert all(re.fullmatch(form, value) for value in column(field, 100, seed=1))


def test_hard_minimum_holds_without_a_pile_up() -> None:
    values = column(number_field(Normal(0, 1), min=0), 20_000, seed=1)

    assert len(values) == 20_000
    assert all(float(value) >= 0 for value in values)
    assert not any(value.startswith("-") for value in values)
    assert values.count("0.00") < 200


def test_both_hard_limits_hold() -> None:
    values = numbers(number_field(Normal(0, 10), min=-1, max=1))

    assert len(values) == 20_000
    assert min(values) >= -1 and max(values) <= 1


def test_category_values_follow_their_weights() -> None:
    field = Field("status", "category", values={"new": 1, "shipped": 3})

    counts = Counter(column(field, 20_000, seed=1))

    assert set(counts) == {"new", "shipped"}
    assert counts["shipped"] / 20_000 == pytest.approx(0.75, abs=0.02)


def test_boolean_follows_its_true_rate() -> None:
    counts = Counter(column(Field("paid", "boolean", true_rate=0.2), 20_000, seed=1))

    assert set(counts) == {"true", "false"}
    assert counts["true"] / 20_000 == pytest.approx(0.2, abs=0.02)


def test_dates_cover_the_range_including_both_ends() -> None:
    field = Field("d", "date", start=date(2026, 1, 1), end=date(2026, 1, 3))

    assert set(column(field, 300, seed=1)) == {
        "2026-01-01",
        "2026-01-02",
        "2026-01-03",
    }


def test_datetimes_are_iso_8601_within_the_range() -> None:
    start, end = datetime(2026, 1, 1, 9), datetime(2026, 1, 1, 17)
    field = Field("t", "datetime", start=start, end=end)

    values = column(field, 200, seed=1)

    assert len(set(values)) > 100
    assert all(start <= datetime.fromisoformat(value) <= end for value in values)


@pytest.mark.parametrize(
    ("kind", "form"),
    [
        ("name", r"\S+( \S+)+"),
        ("email", r"[^@\s]+@example\.(com|org|net)"),
        ("street_address", r"\d+ .+"),
        ("company", r"\S.*"),
    ],
)
def test_text_kinds_look_realistic(kind: str, form: str) -> None:
    values = column(Field("t", "text", kind=kind), 200, seed=1)

    assert len(set(values)) > 150
    assert all(re.fullmatch(form, value) for value in values)


@pytest.mark.parametrize(
    ("pattern", "form"),
    [("ORD-#####", r"ORD-\d{5}"), (r"??-\#\?-#", r"[A-Z]{2}-#\?-\d")],
)
def test_text_patterns(pattern: str, form: str) -> None:
    values = column(Field("t", "text", pattern=pattern), 200, seed=1)

    assert len(set(values)) > 150
    assert all(re.fullmatch(form, value) for value in values)


def test_identifiers_are_numbered_from_id_start() -> None:
    field = Field("id", "identifier")

    assert column(field, 3, seed=1, id_start=10) == ["10", "11", "12"]


@pytest.mark.parametrize(
    ("pattern", "id_start", "expected"),
    [
        ("ORD-#####", 7, ["ORD-00007", "ORD-00008"]),
        ("?#", 9, ["A9", "B0"]),
    ],
)
def test_identifier_patterns_fill_right_to_left(
    pattern: str, id_start: int, expected: list[str]
) -> None:
    field = Field("id", "identifier", pattern=pattern)

    assert column(field, 2, seed=1, id_start=id_start) == expected


def test_separate_identifier_ranges_share_nothing() -> None:
    field = Field("id", "identifier", pattern="??##")

    first = column(field, 1_000, seed=1, id_start=1)
    second = column(field, 1_000, seed=1, id_start=1_001)

    assert len(set(first + second)) == 2_000


def test_column_depends_on_the_seed() -> None:
    field = Field("t", "text", kind="name")

    assert column(field, 20, seed=1) == column(field, 20, seed=1)
    assert column(field, 20, seed=1) != column(field, 20, seed=2)


def test_very_large_numbers_with_many_decimals_can_be_written() -> None:
    field = number_field(Normal(1e20, 1), decimals=10, min=0)

    assert all(
        re.fullmatch(r"\d{21}\.\d{10}|\d{20}\.\d{10}", value)
        for value in column(field, 5, seed=1)
    )
