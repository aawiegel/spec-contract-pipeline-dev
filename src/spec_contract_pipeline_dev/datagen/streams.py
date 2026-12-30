"""Random streams that depend only on the seed."""

import hashlib
import json
import random


def stream(seed: int, field: str, purpose: str) -> random.Random:
    """Return the random stream for one field and purpose.

    Each pair has its own stream, so adding a field or a later pass does not shift
    the values of the others. SHA-256 is used because hash() changes per process.

    Args:
        seed: Seed for the run
        field: Name of the field
        purpose: What the stream is for

    Returns:
        A seeded random stream
    """
    key = json.dumps([seed, field, purpose]).encode()
    return random.Random(int.from_bytes(hashlib.sha256(key).digest()))
