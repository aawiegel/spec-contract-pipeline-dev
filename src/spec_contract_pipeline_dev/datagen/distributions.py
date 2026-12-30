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
    """Whether a value is a number that fits in a float.

    Args:
        value: Anything

    Returns:
        True for a finite int or float, but not a bool
    """
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and -sys.float_info.max <= value <= sys.float_info.max
    )


class Distribution(ABC):
    def problem(self) -> str | None:
        """Describe what is wrong with the parameters, if anything.

        The field reports it, so that the message can name the field.

        Returns:
            The problem, or None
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

        Returns:
            The distribution, or None if it can produce no whole number
        """
        return self

    @abstractmethod
    def _range_problem(self) -> str | None:
        """Check the parameters against each other.

        Returns:
            The problem, or None
        """

    @abstractmethod
    def _draws_fit(self) -> bool:
        """Whether every possible draw is a finite number.

        Returns:
            True if no draw can overflow
        """

    @abstractmethod
    def draw(self, rng: random.Random) -> Callable[[], float]:
        """Make a sampler for this distribution.

        Args:
            rng: Random stream to draw from

        Returns:
            A function that returns one value per call
        """

    @abstractmethod
    def cdf(self, value: float) -> float:
        """The chance of a draw being at most a value.

        Args:
            value: The point to measure up to

        Returns:
            The chance, from 0 to 1
        """


@dataclass(frozen=True)
class Uniform(Distribution):
    low: float
    high: float

    def _range_problem(self) -> str | None:
        """Check that low is below high.

        Returns:
            The problem, or None
        """
        if self.low >= self.high:
            return "distribution 'low' must be less than 'high'"
        return None

    def _draws_fit(self) -> bool:
        """Check that the width of the range is finite.

        Returns:
            True if no draw can overflow
        """
        return math.isfinite(float(self.high) - float(self.low))

    def for_whole_numbers(self) -> "Uniform | None":
        # Widened by half a step, so rounding gives both ends the same chance.
        """Cover the whole numbers in the range evenly.

        Returns:
            The widened distribution, or None if the range holds no whole number
        """
        low, high = math.ceil(self.low), math.floor(self.high)
        return Uniform(low - 0.5, high + 0.5) if low <= high else None

    def draw(self, rng: random.Random) -> Callable[[], float]:
        """Make a uniform sampler.

        Args:
            rng: Random stream to draw from

        Returns:
            A function that returns one value per call
        """
        return lambda: rng.uniform(self.low, self.high)

    def cdf(self, value: float) -> float:
        """The chance of a uniform draw being at most a value.

        Args:
            value: The point to measure up to

        Returns:
            The chance, from 0 to 1
        """
        return min(max((value - self.low) / (self.high - self.low), 0.0), 1.0)


@dataclass(frozen=True)
class Normal(Distribution):
    mean: float
    std: float

    def _range_problem(self) -> str | None:
        """Check that the spread is positive.

        Returns:
            The problem, or None
        """
        if self.std <= 0:
            return "distribution 'std' must be greater than 0"
        return None

    def _draws_fit(self) -> bool:
        """Check that the furthest possible draw is finite.

        Returns:
            True if no draw can overflow
        """
        return math.isfinite(abs(self.mean) + _MOST_DEVIATIONS * float(self.std))

    def draw(self, rng: random.Random) -> Callable[[], float]:
        """Make a normal sampler.

        Args:
            rng: Random stream to draw from

        Returns:
            A function that returns one value per call
        """
        return lambda: rng.gauss(self.mean, self.std)

    def cdf(self, value: float) -> float:
        """The chance of a normal draw being at most a value.

        Args:
            value: The point to measure up to

        Returns:
            The chance, from 0 to 1
        """
        return NormalDist(self.mean, self.std).cdf(value)


@dataclass(frozen=True)
class Lognormal(Distribution):
    median: float
    sigma: float

    def _range_problem(self) -> str | None:
        """Check that the median and sigma are positive.

        Returns:
            The problem, or None
        """
        if self.median <= 0:
            return "distribution 'median' must be greater than 0"
        if self.sigma <= 0:
            return "distribution 'sigma' must be greater than 0"
        return None

    def _draws_fit(self) -> bool:
        """Check that the largest possible draw is finite.

        Returns:
            True if no draw can overflow
        """
        largest = math.log(self.median) + _MOST_DEVIATIONS * float(self.sigma)
        return largest < math.log(sys.float_info.max)

    def draw(self, rng: random.Random) -> Callable[[], float]:
        """Make a lognormal sampler.

        Args:
            rng: Random stream to draw from

        Returns:
            A function that returns one value per call
        """
        mu = math.log(self.median)
        return lambda: rng.lognormvariate(mu, self.sigma)

    def cdf(self, value: float) -> float:
        """The chance of a lognormal draw being at most a value.

        Args:
            value: The point to measure up to

        Returns:
            The chance, from 0 to 1
        """
        if value <= 0:
            return 0.0
        return NormalDist(math.log(self.median), self.sigma).cdf(math.log(value))
