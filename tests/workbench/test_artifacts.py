"""Artifact store (WP02 T009): content-addressed, immutable, atomic writes."""

from __future__ import annotations

import builtins
import hashlib
import os
from pathlib import Path
from typing import Any, cast

import pytest

from semantica.workbench.artifacts import (
    ArtifactCorrupted,
    ArtifactKeyError,
    ArtifactStore,
    ref,
    unref,
)

DATA = b"the quick brown fox \xe4\xb8\xad\xe6\x96\x87"
HEX = hashlib.sha256(DATA).hexdigest()


@pytest.fixture
def store(tmp_path: Path) -> ArtifactStore:
    return ArtifactStore(tmp_path)


def test_round_trip_and_key_form(store: ArtifactStore) -> None:
    digest = store.put_bytes(DATA)
    assert digest == HEX and len(digest) == 64
    assert store.exists(digest) and store.read_bytes(digest) == DATA
    assert store.path(digest) == store.objects_dir / HEX[:2] / HEX
    assert store.verify(digest) is None
    assert ref(digest) == "sha256:" + HEX and unref(ref(digest)) == digest
    assert unref(digest) == digest


def test_same_content_is_stored_once(store: ArtifactStore) -> None:
    first, second = store.put_bytes(DATA), store.put_bytes(DATA)
    assert first == second == HEX
    assert store.hashes() == [HEX]
    assert list(store.tmp_dir.iterdir()) == []


def test_object_is_complete_from_the_moment_it_exists(store: ArtifactStore) -> None:
    """No reader ever sees a partial object: bytes land in ``tmp/`` first."""
    written: list[str] = []
    replace = os.replace

    def spying_replace(src: Any, dst: Any) -> None:
        written.append(Path(dst).name)
        replace(src, dst)

    real_open = open

    def spying_open(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        if "w" in mode or "a" in mode or "+" in mode:
            assert str(file).startswith(str(store.tmp_dir)), f"direct write to {file}"
        return real_open(file, mode, *args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(os, "replace", spying_replace)
        patch.setattr(builtins, "open", spying_open)
        store.put_bytes(DATA)
    assert written == [HEX], "the object appears through exactly one rename"


def test_corrupted_object_is_an_error_not_a_silent_reuse(store: ArtifactStore) -> None:
    digest = store.put_bytes(DATA)
    target = store.path(digest)
    target.write_bytes(b"x" + target.read_bytes()[1:])  # one byte flipped on disk
    with pytest.raises(ArtifactCorrupted) as info:
        store.put_bytes(DATA)
    assert info.value.hash == digest
    assert store.path(
        digest
    ).exists(), "a corrupted object is evidence and is never deleted automatically"
    assert (
        store.path(digest).read_bytes() != DATA
    ), "and it is never overwritten silently"
    assert list(store.tmp_dir.iterdir()) == []


def test_a_failed_rename_leaves_no_object_and_no_temp_file(
    store: ArtifactStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(src: object, dst: object) -> None:
        raise OSError("disk on fire")

    monkeypatch.setattr(os, "replace", explode)
    with pytest.raises(OSError, match="disk on fire"):
        store.put_bytes(DATA)
    assert not store.path(HEX).exists()
    assert list(store.tmp_dir.iterdir()) == [], "the temporary file was cleaned up"
    assert store.hashes() == []


def test_prune_keeps_referenced_and_deletes_orphans(store: ArtifactStore) -> None:
    keep = store.put_bytes(DATA)
    keep_by_ref = store.put_bytes(b"referenced by its prefixed form")
    orphan = store.put_bytes(b"nobody references me")
    assert store.prune_unreferenced([keep, ref(keep_by_ref)]) == 1
    assert store.exists(keep) and store.exists(keep_by_ref) and not store.exists(orphan)


def test_prune_only_touches_objects(store: ArtifactStore) -> None:
    keep = store.put_bytes(DATA)
    stray_in_shard = store.path(keep).parent / "notes.txt"
    stray_in_shard.write_text("not an object")
    stray_top = store.objects_dir / "readme.txt"
    stray_top.write_text("not an object either")
    assert store.prune_unreferenced([]) == 1
    assert not store.exists(keep)
    assert stray_in_shard.exists() and stray_top.exists()
    assert store.hashes() == []


BAD_KEYS = ["", "abc", "A" * 64, "g" * 64, "a" * 63, "a" * 65, None, 42]


@pytest.mark.parametrize("bad", BAD_KEYS)
def test_malformed_keys_are_rejected(store: ArtifactStore, bad: object) -> None:
    key = cast(Any, bad)
    for call in (store.path, store.read_bytes, store.exists):
        with pytest.raises(ArtifactKeyError):
            call(key)
    with pytest.raises(ArtifactKeyError):
        store.prune_unreferenced([key])


@pytest.mark.parametrize("bad", [*BAD_KEYS, "sha256:abc", "sha256:" + "A" * 64])
def test_prune_rejects_malformed_references(store: ArtifactStore, bad: object) -> None:
    with pytest.raises(ArtifactKeyError):
        store.prune_unreferenced([cast(Any, bad)])


def test_bare_hashes_are_rejected_only_where_a_reference_is_expected(
    store: ArtifactStore,
) -> None:
    """``path``/``read_bytes``/``exists`` take bare hashes, not ``sha256:`` refs."""
    with pytest.raises(ArtifactKeyError):
        store.path(ref("a" * 64))


def test_the_temp_file_is_removed_when_another_writer_wins_the_race(
    store: ArtifactStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Between our write and our rename the object appears: our temp file goes."""
    real_fsync = os.fsync

    def fsync_and_sneak_in(fd: int) -> None:
        real_fsync(fd)
        sneaked = store.objects_dir / HEX[:2]
        sneaked.mkdir(parents=True, exist_ok=True)
        (sneaked / HEX).write_bytes(DATA)

    monkeypatch.setattr(os, "fsync", fsync_and_sneak_in)
    assert store.put_bytes(DATA) == HEX
    assert list(store.tmp_dir.iterdir()) == []
    assert store.read_bytes(HEX) == DATA


def test_writes_are_fsynced_before_the_rename_and_the_directory_after(
    store: ArtifactStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: list[tuple[str, str]] = []
    real = {name: getattr(os, name) for name in ("fsync", "replace", "open", "close")}
    real_builtin_open = builtins.open

    def fsync(fd: int) -> None:
        events.append(("fsync", ""))
        real["fsync"](fd)

    def replace(src: Any, dst: Any) -> None:
        events.append(("rename", Path(dst).name))
        real["replace"](src, dst)

    def os_open(path: Any, *args: Any, **kwargs: Any) -> int:
        if isinstance(path, Path) and path.is_dir():
            events.append(("open-dir", path.name))
        return real["open"](path, *args, **kwargs)

    def spy_open(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        if "w" in mode:
            events.append(("write", Path(file).name))
        return real_builtin_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(os, "fsync", fsync)
    monkeypatch.setattr(os, "replace", replace)
    monkeypatch.setattr(os, "open", os_open)
    monkeypatch.setattr(builtins, "open", spy_open)
    store.put_bytes(DATA)
    assert [kind for kind, _ in events] == [
        "write",
        "fsync",  # the temp file, before the rename
        "rename",
        "open-dir",
        "fsync",  # the shard directory, after the rename
    ]
    assert events[0][1].endswith(".tmp") and events[2][1] == HEX
    assert events[3][1] == HEX[:2]


def test_verify_raises_for_a_missing_object_and_ref_validates(
    store: ArtifactStore,
) -> None:
    with pytest.raises(FileNotFoundError):
        store.verify(HEX)
    assert store.verify(store.put_bytes(DATA)) is None
    for bad in ("", "abc", "A" * 64, "sha256:" + "a" * 64, None, 42):
        with pytest.raises(ArtifactKeyError):
            ref(cast(Any, bad))
