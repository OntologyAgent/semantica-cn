"""Canonical JSON and SHA-256 — the one place that defines them for the workbench.

The audit chain and every content hash (snapshots, plans) are computed over the
same byte representation, so changing this module changes every stored hash.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_json(obj: Any) -> bytes:
    """Serialize ``obj`` deterministically: sorted keys, no whitespace, UTF-8.

    Args:
        obj: A JSON-serializable object.

    Returns:
        The canonical UTF-8 bytes.

    Raises:
        TypeError: If ``obj`` is not JSON-serializable.
    """
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    """Return the lowercase hexadecimal SHA-256 of ``data``."""
    return hashlib.sha256(data).hexdigest()
