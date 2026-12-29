"""What a generated file contains, checked as soon as it is built."""

import math
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields
from datetime import date, datetime
from decimal import ROUND_CEILING, ROUND_FLOOR, Context, Decimal
from pathlib import Path
from statistics import NormalDist

TEXT_KINDS = ("name", "email", "street_address", "company")
# The smallest share of draws that must fall within a field's hard limits.
MIN_ACCEPTANCE = 0.01
# Enough digits to round the largest float to the most decimals allowed.
ROUNDING = Context(prec=400)

_NUMERIC_SETTINGS = ("distribution", "min", "max")
_SETTINGS = {
    "integer": _NUMERIC_SETTINGS,
    "decimal": (*_NUMERIC_SETTINGS, "decimals"),
    "text": ("kind", "pattern"),
    "category": ("values",),
    "date": ("start", "end"),
    "datetime": ("start", "end"),
    "boolean": ("true_rate",),
    "identifier": ("pattern",),
}
FIELD_TYPES = tuple(_SETTINGS)


class DefinitionError(ValueError):
    """An invalid definition or argument. The message names what is wrong."""


@dataclass(frozen=True)
class Uniform:
    low: float
    high: float


@dataclass(frozen=True)
class Normal:
    mean: float
    std: float


@dataclass(frozen=True)
class Lognormal:
    median: float
    sigma: float


Distribution = Uniform | Normal | Lognormal
_DISTRIBUTIONS = {"uniform": Uniform, "normal": Normal, "lognormal": Lognormal}


def parse_pattern(pattern: str) -> list[tuple[str, str]]:
    """Split a pattern into (alphabet, "") placeholders and ("", literal) characters."""
    parts: list[tuple[str, str]] = []
    characters = iter(pattern)
    for character in characters:
        if character == "#":
            parts.append(("0123456789", ""))
        elif character == "?":
            parts.append(("ABCDEFGHIJKLMNOPQRSTUVWXYZ", ""))
        elif character == "\\":
            literal = next(characters, None)
            if literal is None:
                raise DefinitionError("pattern ends with an unfinished '\\'")
            parts.append(("", literal))
        else:
            parts.append(("", character))
    return parts


def rounding_step(decimals: int) -> Decimal:
    return Decimal(1).scaleb(-decimals)


def _is_number(value: object) -> bool:
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _cumulative(distribution: Distribution, x: float) -> float:
    match distribution:
        case Uniform(low, high):
            return min(max((x - low) / (high - low), 0.0), 1.0)
        case Normal(mean, std):
            return NormalDist(mean, std).cdf(x)
        case Lognormal(median, sigma):
            if x <= 0:
                return 0.0
            return NormalDist(math.log(median), sigma).cdf(math.log(x))


@dataclass(frozen=True)
class Field:
    name: str
    type: str
    distribution: Distribution | None = None
    min: float | None = None
    max: float | None = None
    decimals: int | None = None
    kind: str | None = None
    pattern: str | None = None
    values: Mapping[str, float] | None = None
    start: date | None = None
    end: date | None = None
    true_rate: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise DefinitionError("field name must be a non-empty string")
        if self.type not in FIELD_TYPES:
            self._fail(
                f"unknown type '{self.type}' (expected one of {', '.join(FIELD_TYPES)})"
            )
        for setting in fields(self)[2:]:
            given = getattr(self, setting.name) is not None
            if given and setting.name not in _SETTINGS[self.type]:
                self._fail(f"'{setting.name}' does not apply to type {self.type}")
        if "\0" in self.name:
            self._fail("name must not contain NUL")
        match self.type:
            case "integer" | "decimal":
                self._check_numeric()
            case "text":
                self._check_text()
            case "category":
                self._check_category()
            case "date" | "datetime":
                self._check_range()
            case "boolean":
                self._check_boolean()
            case "identifier":
                self._check_identifier()

    def _fail(self, message: str) -> None:
        raise DefinitionError(f"field '{self.name}': {message}")

    def _check_numeric(self) -> None:
        distribution = self.distribution
        if not isinstance(distribution, Distribution):
            self._fail("a distribution is required")
        for parameter in fields(distribution):
            if not _is_number(getattr(distribution, parameter.name)):
                self._fail(f"distribution '{parameter.name}' must be a finite number")
        match distribution:
            case Uniform(low, high) if low >= high:
                self._fail("distribution 'low' must be less than 'high'")
            case Normal(_, std) if std <= 0:
                self._fail("distribution 'std' must be greater than 0")
            case Lognormal(median, _) if median <= 0:
                self._fail("distribution 'median' must be greater than 0")
            case Lognormal(_, sigma) if sigma <= 0:
                self._fail("distribution 'sigma' must be greater than 0")
        for limit in ("min", "max"):
            value = getattr(self, limit)
            if value is not None and not _is_number(value):
                self._fail(f"'{limit}' must be a finite number")
        if self.min is not None and self.max is not None and self.min >= self.max:
            self._fail("'min' must be less than 'max'")
        if self.type == "decimal":
            if self.decimals is None:
                object.__setattr__(self, "decimals", 2)
            if type(self.decimals) is not int or not 0 <= self.decimals <= 15:
                self._fail("'decimals' must be a whole number from 0 to 15")
        self._check_feasible()

    def _check_feasible(self) -> None:
        """Reject limits that redrawing could not satisfy in reasonable time."""
        step = rounding_step(self.decimals or 0)
        low, high = self.bounds()
        if low is not None and high is not None and low > high:
            self._fail("no value with this precision lies within the limits")
        half = float(step) / 2
        below = 0.0 if low is None else _cumulative(self.sampling(), float(low) - half)
        above = (
            1.0 if high is None else _cumulative(self.sampling(), float(high) + half)
        )
        if above - below < MIN_ACCEPTANCE:
            self._fail("the distribution almost never falls within the limits")

    def bounds(self) -> tuple[Decimal | None, Decimal | None]:
        """The smallest and largest writable values within the hard limits."""
        step = rounding_step(self.decimals or 0)
        low = high = None
        if self.min is not None:
            low = Decimal(str(self.min)).quantize(step, ROUND_CEILING, ROUNDING)
        if self.max is not None:
            high = Decimal(str(self.max)).quantize(step, ROUND_FLOOR, ROUNDING)
        return low, high

    def sampling(self) -> Distribution:
        """The distribution to draw from before rounding.

        An integer uniform is widened by half a step, so that rounding gives both
        end values the same chance as the others.
        """
        distribution = self.distribution
        if self.type == "integer" and isinstance(distribution, Uniform):
            low, high = math.ceil(distribution.low), math.floor(distribution.high)
            if low > high:
                self._fail("uniform 'low' to 'high' contains no whole number")
            return Uniform(low - 0.5, high + 0.5)
        return distribution

    def _check_text(self) -> None:
        if (self.kind is None) == (self.pattern is None):
            self._fail("set exactly one of 'kind' or 'pattern'")
        if self.kind is not None and self.kind not in TEXT_KINDS:
            self._fail(
                f"unknown kind '{self.kind}' (expected one of {', '.join(TEXT_KINDS)})"
            )
        if self.pattern is not None:
            self._parse_own_pattern()

    def _parse_own_pattern(self) -> list[tuple[str, str]]:
        if (
            not isinstance(self.pattern, str)
            or not self.pattern
            or "\0" in self.pattern
        ):
            self._fail("'pattern' must be a non-empty string without NUL")
        try:
            return parse_pattern(self.pattern)
        except DefinitionError as error:
            self._fail(str(error))

    def _check_identifier(self) -> None:
        if self.pattern is None:
            return
        if not any(alphabet for alphabet, _ in self._parse_own_pattern()):
            self._fail("an identifier pattern needs at least one placeholder")

    def _check_category(self) -> None:
        if not isinstance(self.values, Mapping) or not self.values:
            self._fail("'values' must list at least one value and its weight")
        for value, weight in self.values.items():
            if not isinstance(value, str) or not value or "\0" in value:
                self._fail("'values' must be non-empty strings without NUL")
            if not _is_number(weight) or weight <= 0:
                self._fail(f"'values' weight for '{value}' must be greater than 0")
        object.__setattr__(self, "values", dict(self.values))

    def _check_range(self) -> None:
        wanted = datetime if self.type == "datetime" else date
        for setting in ("start", "end"):
            # An exact type check: datetime is a subclass of date.
            if type(getattr(self, setting)) is not wanted:
                self._fail(f"'{setting}' is required and must be a {wanted.__name__}")
        if wanted is datetime and (self.start.tzinfo is None) != (
            self.end.tzinfo is None
        ):
            self._fail("'start' and 'end' must both have a time zone, or neither")
        if self.start > self.end:
            self._fail("'start' must not be after 'end'")

    def _check_boolean(self) -> None:
        if self.true_rate is None:
            object.__setattr__(self, "true_rate", 0.5)
        if not _is_number(self.true_rate) or not 0 <= self.true_rate <= 1:
            self._fail("'true_rate' must be from 0 to 1")


@dataclass(frozen=True)
class Definition:
    fields: Sequence[Field]

    def __post_init__(self) -> None:
        # Copy so that later changes to the caller's list cannot bypass the checks.
        object.__setattr__(self, "fields", tuple(self.fields))
        if not self.fields:
            raise DefinitionError("fields: at least one field is required")
        seen: set[str] = set()
        for field in self.fields:
            if field.name in seen:
                raise DefinitionError(f"field '{field.name}' is defined more than once")
            seen.add(field.name)


def _distribution(name: object, table: object) -> Distribution:
    where = f"field '{name}': distribution"
    if not isinstance(table, dict):
        raise DefinitionError(f"{where} must be a table")
    parameters = dict(table)
    kind = parameters.pop("kind", None)
    if not isinstance(kind, str) or kind not in _DISTRIBUTIONS:
        raise DefinitionError(f"{where} has unknown kind '{kind}'")
    cls = _DISTRIBUTIONS[kind]
    expected = {parameter.name for parameter in fields(cls)}
    if wrong := sorted(expected ^ parameters.keys()):
        raise DefinitionError(f"{where} has missing or unknown keys: {wrong}")
    return cls(**parameters)


def _field(table: object) -> Field:
    if not isinstance(table, dict):
        raise DefinitionError("fields must be a list of tables")
    name = table.get("name", "")
    if unknown := sorted(table.keys() - {item.name for item in fields(Field)}):
        raise DefinitionError(f"field '{name}': unknown keys {unknown}")
    settings = dict(table)
    if "distribution" in settings:
        settings["distribution"] = _distribution(name, settings["distribution"])
    settings.pop("name", None)
    return Field(name, settings.pop("type", None), **settings)


def load_definition(path: str | Path) -> Definition:
    """Read a definition from a TOML file."""
    try:
        with Path(path).open("rb") as handle:
            document = tomllib.load(handle)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise DefinitionError(f"{path} is not valid TOML: {error}") from error
    if unknown := sorted(document.keys() - {"fields"}):
        raise DefinitionError(f"unknown keys {unknown}")
    tables = document.get("fields", [])
    if not isinstance(tables, list):
        raise DefinitionError("fields must be a list of tables")
    return Definition([_field(table) for table in tables])
