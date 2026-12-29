"""How numbers are spread. Each distribution checks, draws and measures itself."""

import math
import random
import sys
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, fields
from statistics import NormalDist

# random.gauss cannot stray further than this many standard deviations from the mean.
_MOST_DEVIATIONS = 9


def is_number(value: object) -> bool:
    # Comparing, unlike math.isfinite, also copes with integers too big for a float.
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and -sys.float_info.max <= value <= sys.float_info.max
    )


class Distribution(ABC):
    def problem(self) -> str | None:
        """Describe what is wrong with the parameters, if anything.

        The field reports it, so that the message can name the field.
        """
        for parameter in fields(self):
            if not is_number(getattr(self, parameter.name)):
                return f"distribution '{parameter.name}' must be a finite number"
        if problem := self._range_problem():
            return problem
        if not self._draws_fit():
            return "distribution is too large: its values would overflow"
        return None

    def for_whole_numbers(self) -> "Distribution | None":
        """The distribution to draw from when the result is rounded to a whole number.

        None means it can produce no whole number at all.
        """
        return self

    @abstractmethod
    def _range_problem(self) -> str | None: ...

    @abstractmethod
    def _draws_fit(self) -> bool:
        """Whether every possible draw is a finite number."""

    @abstractmethod
    def draw(self, rng: random.Random) -> Callable[[], float]:
        """Return a function that draws one value."""

    @abstractmethod
    def cdf(self, x: float) -> float:
        """The chance of a draw being at most x."""


@dataclass(frozen=True)
class Uniform(Distribution):
    low: float
    high: float

    def _range_problem(self) -> str | None:
        if self.low >= self.high:
            return "distribution 'low' must be less than 'high'"
        return None

    def _draws_fit(self) -> bool:
        return math.isfinite(float(self.high) - float(self.low))

    def for_whole_numbers(self) -> "Uniform | None":
        # Widened by half a step, so rounding gives both ends the same chance.
        low, high = math.ceil(self.low), math.floor(self.high)
        return Uniform(low - 0.5, high + 0.5) if low <= high else None

    def draw(self, rng: random.Random) -> Callable[[], float]:
        return lambda: rng.uniform(self.low, self.high)

    def cdf(self, x: float) -> float:
        return min(max((x - self.low) / (self.high - self.low), 0.0), 1.0)


@dataclass(frozen=True)
class Normal(Distribution):
    mean: float
    std: float

    def _range_problem(self) -> str | None:
        if self.std <= 0:
            return "distribution 'std' must be greater than 0"
        return None

    def _draws_fit(self) -> bool:
        return math.isfinite(abs(self.mean) + _MOST_DEVIATIONS * float(self.std))

    def draw(self, rng: random.Random) -> Callable[[], float]:
        return lambda: rng.gauss(self.mean, self.std)

    def cdf(self, x: float) -> float:
        return NormalDist(self.mean, self.std).cdf(x)


@dataclass(frozen=True)
class Lognormal(Distribution):
    median: float
    sigma: float

    def _range_problem(self) -> str | None:
        if self.median <= 0:
            return "distribution 'median' must be greater than 0"
        if self.sigma <= 0:
            return "distribution 'sigma' must be greater than 0"
        return None

    def _draws_fit(self) -> bool:
        largest = math.log(self.median) + _MOST_DEVIATIONS * float(self.sigma)
        return largest < math.log(sys.float_info.max)

    def draw(self, rng: random.Random) -> Callable[[], float]:
        mu = math.log(self.median)
        return lambda: rng.lognormvariate(mu, self.sigma)

    def cdf(self, x: float) -> float:
        if x <= 0:
            return 0.0
        return NormalDist(math.log(self.median), self.sigma).cdf(math.log(x))
