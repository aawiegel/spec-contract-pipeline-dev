"""Values for each field, drawn from streams that depend only on the seed."""

import hashlib
import json
import random


def stream(seed: int, field: str, purpose: str) -> random.Random:
    """Return the random stream for one field and purpose.

    Each pair has its own stream, so adding a field or a later pass does not shift
    the values of the others. SHA-256 is used because hash() changes per process.
    """
    key = json.dumps([seed, field, purpose]).encode()
    return random.Random(int.from_bytes(hashlib.sha256(key).digest()))
