import re
import statistics
from collections import Counter
from datetime import date, datetime

import pytest

from spec_contract_pipeline_dev.datagen import (
    BooleanField,
    CategoryField,
    DateField,
    DatetimeField,
    DecimalField,
    Field,
    IdentifierField,
    IntegerField,
    Lognormal,
    Normal,
    TextField,
    Uniform,
)
from spec_contract_pipeline_dev.datagen.distributions import Distribution
from spec_contract_pipeline_dev.datagen.fields import NumericField


def number_field(
    distribution: Distribution,
    cls: type[NumericField] = DecimalField,
    **settings: object,
) -> NumericField:
    """Build a numeric field for a test."""
    return cls("x", distribution, **settings)


def numbers(field: Field, rows: int = 20_000) -> list[float]:
    """Draw a column as floats."""
    return [float(value) for value in field.column(rows, seed=1)]


def test_column_has_one_value_per_row() -> None:
    """A column is as long as requested."""
    values = BooleanField("flag").column(7, seed=1)

    assert len(values) == 7, "A column must have one value per row."
    assert set(values) <= {"true", "false"}, (
        "Booleans must be written as true or false."
    )


def test_integer_uniform_covers_both_ends_evenly() -> None:
    """Both ends of an integer range are equally likely."""
    field = number_field(Uniform(1, 6), cls=IntegerField)

    counts = Counter(field.column(60_000, seed=1))

    assert sorted(counts) == ["1", "2", "3", "4", "5", "6"], (
        "Every integer in the range must appear."
    )
    assert all(9_500 < count < 10_500 for count in counts.values()), (
        "Both ends must be as likely as the middle."
    )


def test_normal_has_the_requested_mean_and_spread() -> None:
    """Normal draws match their parameters."""
    values = numbers(number_field(Normal(100, 15)))

    assert statistics.mean(values) == pytest.approx(100, abs=0.5), (
        "The mean must match the parameter."
    )
    assert statistics.stdev(values) == pytest.approx(15, abs=0.5), (
        "The spread must match the parameter."
    )


def test_lognormal_is_skewed_around_its_median() -> None:
    """Lognormal draws have a long right tail."""
    values = numbers(number_field(Lognormal(40, 0.8)))

    assert statistics.median(values) == pytest.approx(40, rel=0.03), (
        "The median must match the parameter."
    )
    assert statistics.mean(values) > 1.2 * statistics.median(values), (
        "Lognormal values must be skewed upwards."
    )


@pytest.mark.parametrize(("decimals", "form"), [(2, r"\d+\.\d\d"), (0, r"\d+")])
def test_decimal_values_have_the_requested_places(decimals: int, form: str) -> None:
    """Decimals are written to the set places."""
    field = number_field(Uniform(0, 10), decimals=decimals)

    values = field.column(100, seed=1)

    assert len(values) == 100, "Every requested row must be written."
    assert all(re.fullmatch(form, value) for value in values), (
        "Values must use the requested places."
    )


def test_hard_minimum_holds_without_a_pile_up() -> None:
    """Values are redrawn, not clamped, at a limit."""
    values = number_field(Normal(0, 1), min=0).column(20_000, seed=1)

    assert len(values) == 20_000, "Every requested row must be written."
    assert all(float(value) >= 0 for value in values), (
        "No value may fall below the minimum."
    )
    assert not any(value.startswith("-") for value in values), (
        "Zero must not be written as negative."
    )
    assert values.count("0.00") < 200, (
        "Out-of-range draws must not pile up on the limit."
    )


def test_both_hard_limits_hold() -> None:
    """Values stay between both limits."""
    values = numbers(number_field(Normal(0, 10), min=-1, max=1))

    assert len(values) == 20_000, "Every requested row must be written."
    assert min(values) >= -1 and max(values) <= 1, "Values must respect both limits."


def test_category_values_follow_their_weights() -> None:
    """Weights set how often values appear."""
    field = CategoryField("status", values={"new": 1, "shipped": 3})

    counts = Counter(field.column(20_000, seed=1))

    assert set(counts) == {"new", "shipped"}, "Only listed values may appear."
    assert counts["shipped"] / 20_000 == pytest.approx(0.75, abs=0.02), (
        "Frequencies must follow the weights."
    )


def test_boolean_follows_its_true_rate() -> None:
    """The true rate sets how often true appears."""
    counts = Counter(BooleanField("paid", true_rate=0.2).column(20_000, seed=1))

    assert set(counts) == {"true", "false"}, (
        "Booleans must be written as true or false."
    )
    assert counts["true"] / 20_000 == pytest.approx(0.2, abs=0.02), (
        "The share of true must follow the rate."
    )


def test_dates_cover_the_range_including_both_ends() -> None:
    """Date ranges are inclusive."""
    field = DateField("d", start=date(2026, 1, 1), end=date(2026, 1, 3))

    assert set(field.column(300, seed=1)) == {
        "2026-01-01",
        "2026-01-02",
        "2026-01-03",
    }, "The range must include both ends and nothing else."


def test_datetimes_are_iso_8601_within_the_range() -> None:
    """Datetimes parse and stay in range."""
    start, end = datetime(2026, 1, 1, 9), datetime(2026, 1, 1, 17)
    field = DatetimeField("t", start=start, end=end)

    values = field.column(200, seed=1)

    assert len(set(values)) > 100, "Datetimes must vary across the range."
    assert all(start <= datetime.fromisoformat(value) <= end for value in values), (
        "Datetimes must stay within the range."
    )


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
    """Each text kind has a plausible shape."""
    values = TextField("t", kind=kind).column(200, seed=1)

    assert len(set(values)) > 150, "Text must be varied."
    assert all(re.fullmatch(form, value) for value in values), (
        "Text must have the shape of its kind."
    )


@pytest.mark.parametrize(
    ("pattern", "form"),
    [("ORD-#####", r"ORD-\d{5}"), (r"??-\#\?-#", r"[A-Z]{2}-#\?-\d")],
)
def test_text_patterns(pattern: str, form: str) -> None:
    """Pattern text follows its placeholders and escapes."""
    values = TextField("t", pattern=pattern).column(200, seed=1)

    assert len(set(values)) > 150, "Text must be varied."
    assert all(re.fullmatch(form, value) for value in values), (
        "Text must follow the pattern."
    )


def test_identifiers_are_numbered_from_id_start() -> None:
    """Numbering begins at id_start."""
    field = IdentifierField("id")

    assert field.column(3, seed=1, id_start=10) == ["10", "11", "12"], (
        "Numbering must start at id_start."
    )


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
    """Numbers fill placeholders from the right."""
    field = IdentifierField("id", pattern=pattern)

    assert field.column(2, seed=1, id_start=id_start) == expected, (
        "Numbers must fill the pattern from the right."
    )


def test_separate_identifier_ranges_share_nothing() -> None:
    """Separate ranges do not collide."""
    field = IdentifierField("id", pattern="??##")

    first = field.column(1_000, seed=1, id_start=1)
    second = field.column(1_000, seed=1, id_start=1_001)

    assert len(set(first + second)) == 2_000, "Separate ranges must not collide."


def test_column_depends_on_the_seed() -> None:
    """The seed alone decides the values."""
    field = TextField("t", kind="name")

    assert field.column(20, seed=1) == field.column(20, seed=1), (
        "The same seed must repeat."
    )
    assert field.column(20, seed=1) != field.column(20, seed=2), (
        "A new seed must change the values."
    )


def test_very_large_numbers_with_many_decimals_can_be_written() -> None:
    """Rounding copes with large numbers."""
    field = number_field(Normal(1e20, 1), decimals=10, min=0)

    values = field.column(5, seed=1)

    assert len(values) == 5, "Every requested row must be written."
    assert all(
        re.fullmatch(r"\d{21}\.\d{10}|\d{20}\.\d{10}", value) for value in values
    ), "Large values must keep all their decimals."
