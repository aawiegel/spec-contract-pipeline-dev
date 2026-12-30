"""One class per field type. Each checks its own settings and makes its own values."""

import math
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, Context, Decimal
from typing import ClassVar, NoReturn

from faker import Faker

from .distributions import Distribution, is_number
from .errors import DefinitionError
from .streams import stream

TEXT_KINDS = {
    "name": "name",
    "email": "safe_email",
    "street_address": "street_address",
    "company": "company",
}
# The smallest share of draws that must fall within a field's hard limits.
MIN_ACCEPTANCE = 0.01
# Enough digits to round the largest float to the most decimals allowed.
ROUNDING = Context(prec=400)


@dataclass(frozen=True)
class Field(ABC):
    """A named column. To add a type, subclass this and list it in FIELD_CLASSES."""

    name: str
    type: ClassVar[str]

    def __post_init__(self) -> None:
        """Check the name, then the type's own settings."""
        if not isinstance(self.name, str) or not self.name.strip():
            raise DefinitionError("field name must be a non-empty string")
        if "\0" in self.name:
            self._fail("name must not contain NUL")
        self._check()

    def _check(self) -> None:
        """Check the type's own settings and fill in defaults."""

    def check_request(self, rows: int, id_start: int) -> None:
        """Check what can only be known once the number of rows is.

        Args:
            rows: How many rows were asked for
            id_start: First identifier number
        """

    @abstractmethod
    def column(self, rows: int, seed: int, id_start: int = 1) -> list[str]:
        """Return the clean values, as written to the file.

        Args:
            rows: How many values to make
            seed: Seed for the run
            id_start: First identifier number

        Returns:
            One string per row
        """

    def _fail(self, message: str) -> NoReturn:
        """Raise an error that names this field.

        Args:
            message: What is wrong
        """
        raise DefinitionError(f"field '{self.name}': {message}")


@dataclass(frozen=True)
class NumericField(Field):
    distribution: Distribution
    min: float | None = None
    max: float | None = None

    def _places(self) -> int:
        """Count the decimal places to write.

        Returns:
            The number of places
        """
        return 0

    def _sampling(self) -> Distribution:
        """Choose the distribution to draw from.

        Returns:
            The distribution
        """
        return self.distribution

    def _check(self) -> None:
        """Check the distribution and the hard limits."""
        if not isinstance(self.distribution, Distribution):
            self._fail("a distribution is required")
        if problem := self.distribution.problem():
            self._fail(problem)

        for limit in ("min", "max"):
            value = getattr(self, limit)
            if value is not None and not is_number(value):
                self._fail(f"'{limit}' must be a finite number")

        if self.min is not None and self.max is not None and self.min >= self.max:
            self._fail("'min' must be less than 'max'")
        self._check_feasible()

    def _check_feasible(self) -> None:
        """Reject limits that redrawing could not satisfy in reasonable time."""
        sampling = self._sampling()
        half = float(Decimal(1).scaleb(-self._places())) / 2
        low, high = self._bounds()
        if low is not None and high is not None and low > high:
            self._fail("no value with this precision lies within the limits")

        below = 0.0 if low is None else sampling.cdf(float(low) - half)
        above = 1.0 if high is None else sampling.cdf(float(high) + half)
        if above - below < MIN_ACCEPTANCE:
            self._fail("the distribution almost never falls within the limits")

    def _bounds(self) -> tuple[Decimal | None, Decimal | None]:
        """The smallest and largest writable values within the hard limits.

        Returns:
            The lower and upper bound, each None if unset
        """
        step = Decimal(1).scaleb(-self._places())
        low = high = None
        if self.min is not None:
            low = Decimal(str(self.min)).quantize(step, ROUND_CEILING, ROUNDING)
        if self.max is not None:
            high = Decimal(str(self.max)).quantize(step, ROUND_FLOOR, ROUNDING)
        return low, high

    def column(self, rows: int, seed: int, id_start: int = 1) -> list[str]:
        # Values outside the limits are redrawn, so none pile up on them.
        """Draw numbers that fall within the hard limits.

        Args:
            rows: How many values to make
            seed: Seed for the run
            id_start: First identifier number

        Returns:
            One string per row
        """
        draw = self._sampling().draw(stream(seed, self.name, "value"))
        step = Decimal(1).scaleb(-self._places())
        low, high = self._bounds()

        result: list[str] = []
        while len(result) < rows:
            value = Decimal(draw()).quantize(step, context=ROUNDING)
            if (low is not None and value < low) or (high is not None and value > high):
                continue
            # Never write "-0".
            result.append(f"{value if value else abs(value):f}")
        return result


@dataclass(frozen=True)
class IntegerField(NumericField):
    type: ClassVar[str] = "integer"

    def _sampling(self) -> Distribution:
        """Adapt the distribution to whole numbers.

        Returns:
            The distribution
        """
        sampling = self.distribution.for_whole_numbers()
        if sampling is None:
            self._fail("the distribution contains no whole number")
        return sampling


@dataclass(frozen=True)
class DecimalField(NumericField):
    type: ClassVar[str] = "decimal"
    decimals: int = 2

    def _places(self) -> int:
        """Count the decimal places to write.

        Returns:
            The number of places
        """
        return self.decimals

    def _check(self) -> None:
        """Check the decimal places, then the numeric settings."""
        if type(self.decimals) is not int or not 0 <= self.decimals <= 15:
            self._fail("'decimals' must be a whole number from 0 to 15")
        super()._check()


class _Pattern:
    """Text such as ORD-#####: '#' is a digit, '?' a letter, '\\' escapes."""

    ALPHABETS: ClassVar[dict[str, str]] = {
        "#": "0123456789",
        "?": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    }

    def __init__(self, text: str) -> None:
        # Each part is (alphabet, "") for a placeholder or ("", literal).
        """Split the pattern into placeholders and literals.

        Args:
            text: The pattern
        """
        self.parts: list[tuple[str, str]] = []
        characters = iter(text)
        for character in characters:
            if character in self.ALPHABETS:
                self.parts.append((self.ALPHABETS[character], ""))
                continue
            if character == "\\":
                character = next(characters, None)
                if character is None:
                    raise DefinitionError("pattern ends with an unfinished '\\'")
            self.parts.append(("", character))

    @property
    def capacity(self) -> int:
        """How many different values the placeholders can hold.

        Returns:
            The count
        """
        result = 1
        for alphabet, _ in self.parts:
            result *= len(alphabet) or 1
        return result

    @property
    def has_placeholder(self) -> bool:
        """Whether the pattern has anything to fill in.

        Returns:
            True if there is a placeholder
        """
        return any(alphabet for alphabet, _ in self.parts)

    def numbered(self, number: int) -> str:
        """Write a number into the placeholders, from the rightmost one leftwards.

        Args:
            number: The number to write

        Returns:
            The filled pattern
        """
        characters = []
        for alphabet, literal in reversed(self.parts):
            if alphabet:
                number, digit = divmod(number, len(alphabet))
                characters.append(alphabet[digit])
            else:
                characters.append(literal)
        return "".join(reversed(characters))


@dataclass(frozen=True)
class _PatternedField(Field):
    def _parse(self, pattern: object) -> _Pattern:
        """Parse a pattern setting.

        Args:
            pattern: The setting to parse

        Returns:
            The parsed pattern
        """
        if not isinstance(pattern, str) or not pattern or "\0" in pattern:
            self._fail("'pattern' must be a non-empty string without NUL")
        try:
            return _Pattern(pattern)
        except DefinitionError as error:
            self._fail(str(error))


@dataclass(frozen=True)
class TextField(_PatternedField):
    type: ClassVar[str] = "text"
    kind: str | None = None
    pattern: str | None = None

    def _check(self) -> None:
        """Check that exactly one valid way of making text is set."""
        if (self.kind is None) == (self.pattern is None):
            self._fail("set exactly one of 'kind' or 'pattern'")
        if self.pattern is not None:
            self._parse(self.pattern)
        elif not isinstance(self.kind, str) or self.kind not in TEXT_KINDS:
            self._fail(
                f"unknown kind '{self.kind}' (expected one of {', '.join(TEXT_KINDS)})"
            )

    def column(self, rows: int, seed: int, id_start: int = 1) -> list[str]:
        """Make realistic text, or fill in the pattern.

        Args:
            rows: How many values to make
            seed: Seed for the run
            id_start: First identifier number

        Returns:
            One string per row
        """
        if self.kind is not None:
            fake = Faker("en_US")
            fake.seed_instance(stream(seed, self.name, "faker").getrandbits(64))
            make = getattr(fake, TEXT_KINDS[self.kind])
            return [make() for _ in range(rows)]
        rng = stream(seed, self.name, "value")
        parts = self._parse(self.pattern).parts
        return [
            "".join(
                rng.choice(alphabet) if alphabet else literal
                for alphabet, literal in parts
            )
            for _ in range(rows)
        ]


@dataclass(frozen=True)
class CategoryField(Field):
    type: ClassVar[str] = "category"
    values: Mapping[str, float]

    def _check(self) -> None:
        """Check the values and their weights."""
        if not isinstance(self.values, Mapping) or not self.values:
            self._fail("'values' must list at least one value and its weight")
        for value, weight in self.values.items():
            if not isinstance(value, str) or not value or "\0" in value:
                self._fail("'values' must be non-empty strings without NUL")
            if not is_number(weight) or weight <= 0:
                self._fail(f"'values' weight for '{value}' must be greater than 0")
        if not math.isfinite(sum(float(weight) for weight in self.values.values())):
            self._fail("the total of the 'values' weights is too large")
        object.__setattr__(self, "values", dict(self.values))

    def column(self, rows: int, seed: int, id_start: int = 1) -> list[str]:
        """Choose values according to their weights.

        Args:
            rows: How many values to make
            seed: Seed for the run
            id_start: First identifier number

        Returns:
            One string per row
        """
        rng = stream(seed, self.name, "value")
        return rng.choices(
            list(self.values), weights=list(self.values.values()), k=rows
        )


@dataclass(frozen=True)
class _RangeField(Field):
    """A point in time drawn evenly from start to end, including both."""

    start: date
    end: date
    value_class: ClassVar[type[date]]
    step: ClassVar[timedelta]

    def _check(self) -> None:
        """Check the types and order of the start and end."""
        for setting in ("start", "end"):
            # An exact type check: datetime is a subclass of date.
            if type(getattr(self, setting)) is not self.value_class:
                self._fail(
                    f"'{setting}' is required and must be a {self.value_class.__name__}"
                )
        self._check_comparable()
        if self.start > self.end:
            self._fail("'start' must not be after 'end'")

    def _check_comparable(self) -> None:
        """Check that the start and end can be compared."""

    def column(self, rows: int, seed: int, id_start: int = 1) -> list[str]:
        """Draw points in time evenly across the range.

        Args:
            rows: How many values to make
            seed: Seed for the run
            id_start: First identifier number

        Returns:
            One string per row
        """
        rng = stream(seed, self.name, "value")
        steps = (self.end - self.start) // self.step
        return [
            (self.start + rng.randint(0, steps) * self.step).isoformat()
            for _ in range(rows)
        ]


@dataclass(frozen=True)
class DateField(_RangeField):
    type: ClassVar[str] = "date"
    value_class = date
    step = timedelta(days=1)


@dataclass(frozen=True)
class DatetimeField(_RangeField):
    type: ClassVar[str] = "datetime"
    start: datetime
    end: datetime
    value_class = datetime
    step = timedelta(seconds=1)

    def _check_comparable(self) -> None:
        """Check that both ends agree on having a time zone."""
        if (self.start.tzinfo is None) != (self.end.tzinfo is None):
            self._fail("'start' and 'end' must both have a time zone, or neither")


@dataclass(frozen=True)
class BooleanField(Field):
    type: ClassVar[str] = "boolean"
    true_rate: float = 0.5

    def _check(self) -> None:
        """Check that the true rate is a share."""
        if not is_number(self.true_rate) or not 0 <= self.true_rate <= 1:
            self._fail("'true_rate' must be from 0 to 1")

    def column(self, rows: int, seed: int, id_start: int = 1) -> list[str]:
        """Draw true and false at the requested rate.

        Args:
            rows: How many values to make
            seed: Seed for the run
            id_start: First identifier number

        Returns:
            One string per row
        """
        rng = stream(seed, self.name, "value")
        return [
            "true" if rng.random() < self.true_rate else "false" for _ in range(rows)
        ]


@dataclass(frozen=True)
class IdentifierField(_PatternedField):
    """Numbered in row order from id_start, so separate files need not collide."""

    type: ClassVar[str] = "identifier"
    pattern: str | None = None

    def _check(self) -> None:
        """Check that any pattern has a placeholder."""
        if self.pattern is None:
            return
        if not self._parse(self.pattern).has_placeholder:
            self._fail("an identifier pattern needs at least one placeholder")

    def check_request(self, rows: int, id_start: int) -> None:
        """Check that the pattern can hold the last number.

        Args:
            rows: How many rows were asked for
            id_start: First identifier number
        """
        if self.pattern is None or rows == 0:
            return
        capacity = self._parse(self.pattern).capacity
        if id_start + rows - 1 >= capacity:
            self._fail(
                f"pattern '{self.pattern}' holds numbers below {capacity}, "
                f"but the last one needed is {id_start + rows - 1}"
            )

    def column(self, rows: int, seed: int, id_start: int = 1) -> list[str]:
        """Number the rows in order.

        Args:
            rows: How many values to make
            seed: Seed for the run
            id_start: First identifier number

        Returns:
            One string per row
        """
        numbers = range(id_start, id_start + rows)
        if self.pattern is None:
            return [str(number) for number in numbers]
        pattern = self._parse(self.pattern)
        return [pattern.numbered(number) for number in numbers]


FIELD_CLASSES: dict[str, type[Field]] = {
    cls.type: cls
    for cls in (
        IntegerField,
        DecimalField,
        TextField,
        CategoryField,
        DateField,
        DatetimeField,
        BooleanField,
        IdentifierField,
    )
}
