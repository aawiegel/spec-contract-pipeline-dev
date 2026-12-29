"""Values for each field, drawn from streams that depend only on the seed."""

import hashlib
import json
import math
import random
from collections.abc import Callable
from datetime import timedelta
from decimal import Decimal

from faker import Faker

from .definition import (
    ROUNDING,
    Field,
    Lognormal,
    Normal,
    Uniform,
    parse_pattern,
    rounding_step,
)


def stream(seed: int, field: str, purpose: str) -> random.Random:
    """Return the random stream for one field and purpose.

    Each pair has its own stream, so adding a field or a later pass does not shift
    the values of the others. SHA-256 is used because hash() changes per process.
    """
    key = json.dumps([seed, field, purpose]).encode()
    return random.Random(int.from_bytes(hashlib.sha256(key).digest()))


def column(field: Field, rows: int, seed: int, id_start: int = 1) -> list[str]:
    """Return the clean values of one field, as written to the file."""
    rng = stream(seed, field.name, "value")
    match field.type:
        case "integer" | "decimal":
            return _numbers(field, rows, rng)
        case "text" if field.kind:
            return _realistic(field, rows, seed)
        case "text":
            parts = parse_pattern(field.pattern)
            return [
                "".join(
                    rng.choice(alphabet) if alphabet else literal
                    for alphabet, literal in parts
                )
                for _ in range(rows)
            ]
        case "category":
            return rng.choices(
                list(field.values), weights=list(field.values.values()), k=rows
            )
        case "date":
            days = (field.end - field.start).days
            return [
                (field.start + timedelta(days=rng.randint(0, days))).isoformat()
                for _ in range(rows)
            ]
        case "datetime":
            seconds = int((field.end - field.start).total_seconds())
            return [
                (field.start + timedelta(seconds=rng.randint(0, seconds))).isoformat()
                for _ in range(rows)
            ]
        case "boolean":
            return [
                "true" if rng.random() < field.true_rate else "false"
                for _ in range(rows)
            ]
        case "identifier":
            return _identifiers(field, rows, id_start)


def _draw(field: Field, rng: random.Random) -> Callable[[], float]:
    match field.sampling():
        case Uniform(low, high):
            return lambda: rng.uniform(low, high)
        case Normal(mean, std):
            return lambda: rng.gauss(mean, std)
        case Lognormal(median, sigma):
            mu = math.log(median)
            return lambda: rng.lognormvariate(mu, sigma)


def _numbers(field: Field, rows: int, rng: random.Random) -> list[str]:
    """Draw numbers, redrawing any outside the limits so none pile up on them."""
    draw = _draw(field, rng)
    step = rounding_step(field.decimals or 0)
    low, high = field.bounds()
    result: list[str] = []
    while len(result) < rows:
        value = Decimal(draw()).quantize(step, context=ROUNDING)
        if (low is not None and value < low) or (high is not None and value > high):
            continue
        # Never write "-0".
        result.append(f"{value if value else abs(value):f}")
    return result


def _realistic(field: Field, rows: int, seed: int) -> list[str]:
    fake = Faker("en_US")
    fake.seed_instance(stream(seed, field.name, "faker").getrandbits(64))
    make = {
        "name": fake.name,
        "email": fake.safe_email,
        "street_address": fake.street_address,
        "company": fake.company,
    }[field.kind]
    return [make() for _ in range(rows)]


def _identifiers(field: Field, rows: int, id_start: int) -> list[str]:
    numbers = range(id_start, id_start + rows)
    if field.pattern is None:
        return [str(number) for number in numbers]
    parts = parse_pattern(field.pattern)
    return [_fill(parts, number) for number in numbers]


def _fill(parts: list[tuple[str, str]], number: int) -> str:
    """Write a number into the placeholders, from the rightmost one leftwards."""
    characters = []
    for alphabet, literal in reversed(parts):
        if alphabet:
            number, digit = divmod(number, len(alphabet))
            characters.append(alphabet[digit])
        else:
            characters.append(literal)
    return "".join(reversed(characters))
