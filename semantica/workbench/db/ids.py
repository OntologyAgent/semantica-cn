"""ULID identifiers (26 characters, Crockford Base32) with the standard library only.

A ULID is 48 bits of millisecond timestamp followed by 80 bits of randomness.
Within one millisecond the random part increments instead of being re-drawn, so
identifiers created in the same millisecond sort in creation order.
"""

from __future__ import annotations

import secrets
import threading
import time

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
LENGTH = 26
_TIME_BITS, _TIME_LEN = 48, 10
_RANDOM_BITS, _RANDOM_LEN = 80, 16
_DECODE = {char: index for index, char in enumerate(ALPHABET)}

_lock = threading.Lock()
_last_ms = -1
_last_random = 0


def _encode(value: int, length: int) -> str:
    chars = ["0"] * length
    for index in range(length - 1, -1, -1):
        value, remainder = divmod(value, 32)
        chars[index] = ALPHABET[remainder]
    return "".join(chars)


def new_ulid() -> str:
    """Return a new ULID; monotonic within a millisecond, time-ordered across.

    Generation order equals lexical order, also right after the clock steps
    backwards: the timestamp part never goes below the last one handed out.

    Returns:
        26-character Crockford Base32 string.
    """
    global _last_ms, _last_random
    with _lock:
        ms = time.time_ns() // 1_000_000
        if ms <= _last_ms:
            # Same (or earlier, after a clock adjustment) millisecond: keep the
            # timestamp, advance the random part.
            ms = _last_ms
            _last_random += 1
            if _last_random >= 1 << _RANDOM_BITS:
                # 2^80 values in one millisecond cannot really happen; wait it out.
                while ms <= _last_ms:
                    ms = time.time_ns() // 1_000_000
                _last_random = secrets.randbits(_RANDOM_BITS)
        else:
            _last_random = secrets.randbits(_RANDOM_BITS)
        _last_ms = ms
        return _encode(ms, _TIME_LEN) + _encode(_last_random, _RANDOM_LEN)


def is_ulid(value: object) -> bool:
    """Return whether ``value`` is a syntactically valid ULID string."""
    if not isinstance(value, str) or len(value) != LENGTH:
        return False
    return all(char in _DECODE for char in value)


def ulid_timestamp(value: str) -> int:
    """Return the millisecond timestamp encoded in a ULID.

    Args:
        value: A ULID string.

    Returns:
        Milliseconds since the Unix epoch.

    Raises:
        ValueError: If ``value`` is not a ULID.
    """
    if not is_ulid(value):
        raise ValueError(f"not a ULID: {value!r}")
    ms = 0
    for char in value[:_TIME_LEN]:
        ms = ms * 32 + _DECODE[char]
    return ms
