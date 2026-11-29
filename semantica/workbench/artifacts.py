"""Content-addressed, immutable artifact store.

Snapshots, imported originals, exports and report bodies live here; database
rows only keep the hash. An object, once written, is never changed: a write
lands in a temporary file, is flushed and fsynced, then atomically renamed;
when the hash already exists the stored bytes are re-hashed and a mismatch is
an error rather than a silent reuse.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
from collections.abc import Iterable
from pathlib import Path

from semantica.workbench.db.ids import new_ulid

_HEX = re.compile(r"^[0-9a-f]{64}$")
PREFIX = "sha256:"


class ArtifactCorrupted(RuntimeError):
    """An object stored under ``hash`` does not hash to ``hash``."""

    def __init__(self, digest: str) -> None:
        super().__init__(
            f"artifact {digest} is corrupted: content does not match its key"
        )
        self.hash = digest


class ArtifactKeyError(ValueError):
    """A key is not a 64-character lowercase hexadecimal SHA-256."""

    def __init__(self, key: object) -> None:
        super().__init__(f"not an artifact hash (64 lowercase hex characters): {key!r}")
        self.key = key


def check_hash(digest: str) -> str:
    """Return ``digest`` if it is a 64-character lowercase hex SHA-256.

    Raises:
        ArtifactKeyError: Otherwise.
    """
    if not isinstance(digest, str) or not _HEX.match(digest):
        raise ArtifactKeyError(digest)
    return digest


def ref(digest: str) -> str:
    """Return the wire/reference form ``sha256:<hex>`` used in contracts.

    Raises:
        ArtifactKeyError: If ``digest`` is not a bare hex hash.
    """
    return PREFIX + check_hash(digest)


def unref(reference: str) -> str:
    """Return the bare hex hash from a reference (with or without the prefix).

    Raises:
        ArtifactKeyError: If ``reference`` is not a string.
    """
    if not isinstance(reference, str):
        raise ArtifactKeyError(reference)
    return reference[len(PREFIX) :] if reference.startswith(PREFIX) else reference


class ArtifactStore:
    """Objects at ``<root>/artifacts/<first two hex digits>/<hash>``."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.objects_dir = self.root / "artifacts"
        self.tmp_dir = self.root / "tmp"
        self.objects_dir.mkdir(parents=True, exist_ok=True)
        self.tmp_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _check(digest: str) -> str:
        return check_hash(digest)

    def path(self, digest: str) -> Path:
        """Return the object path for ``digest`` (validated, no I/O)."""
        return self.objects_dir / self._check(digest)[:2] / self._check(digest)

    @staticmethod
    def hash_bytes(data: bytes) -> str:
        """Return the SHA-256 hex digest of ``data``."""
        return hashlib.sha256(data).hexdigest()

    def put_bytes(self, data: bytes) -> str:
        """Store ``data`` under its hash and return the hash.

        If the object already exists it is verified instead of rewritten.

        Raises:
            ArtifactCorrupted: If an existing object does not match its key.
        """
        digest = self.hash_bytes(data)
        target = self.path(digest)
        if target.exists():
            self.verify(digest)
            return digest
        tmp = self.tmp_dir / f"{new_ulid()}.tmp"
        try:
            with open(tmp, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            if target.exists():  # written concurrently between check and rename
                self.verify(digest)
                return digest
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(tmp, target)
            self._fsync_dir(target.parent)
        finally:
            # After a successful rename the temp file no longer exists; on any
            # other exit (error, or the concurrent hit above) it is removed.
            # A cleanup failure must not hide the real outcome; the next
            # open_workspace clears tmp/ anyway.
            with contextlib.suppress(OSError):
                tmp.unlink(missing_ok=True)
        return digest

    @staticmethod
    def _fsync_dir(directory: Path) -> None:
        if os.name == "nt":  # pragma: no cover - Windows cannot open directories
            return
        fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def verify(self, digest: str) -> bool:
        """Re-hash the stored object; return ``True`` or raise.

        Raises:
            ArtifactCorrupted: On a mismatch (the object is left in place as
                evidence; it is never deleted automatically).
            FileNotFoundError: If the object is absent.
        """
        stored = self.read_bytes(digest)
        if self.hash_bytes(stored) != digest:
            raise ArtifactCorrupted(digest)
        return True

    def exists(self, digest: str) -> bool:
        return self.path(digest).is_file()

    def open(self, digest: str):
        """Open the object for reading in binary mode."""
        return open(self.path(digest), "rb")

    def read_bytes(self, digest: str) -> bytes:
        """Return the object's bytes; ``FileNotFoundError`` if absent."""
        with self.open(digest) as handle:
            return handle.read()

    def hashes(self) -> list[str]:
        """Every stored object hash (for pruning and consistency checks).

        Only regular files named like an object inside their own shard count;
        anything else under ``artifacts/`` is not an object and is never pruned.
        """
        found: list[str] = []
        for shard in sorted(self.objects_dir.iterdir()):
            if shard.is_dir() and len(shard.name) == 2:
                found.extend(
                    p.name
                    for p in sorted(shard.iterdir())
                    if p.is_file()
                    and p.name.startswith(shard.name)
                    and _HEX.match(p.name)
                )
        return found

    def prune_unreferenced(self, referenced: Iterable[str]) -> int:
        """Delete objects whose hash is not in ``referenced``; return the count.

        Args:
            referenced: Hashes or ``sha256:`` references that must be kept.
        """
        keep = {self._check(unref(item)) for item in referenced}
        removed = 0
        for digest in self.hashes():
            if digest not in keep:
                self.path(digest).unlink()
                removed += 1
        return removed
