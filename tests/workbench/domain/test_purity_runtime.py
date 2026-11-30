"""Self-checks of the runtime purity hook (``conftest.py`` here): code that
runs *under a domain module name* is seen whatever spelling it uses. The
tests are marked ``purity_probe`` so the fixture that asserts "nothing was
touched" lets their deliberate events through; each test checks them itself."""

from __future__ import annotations

import pytest

from tests.workbench.domain import conftest as purity

pytestmark = pytest.mark.purity_probe

PROBE = purity.DOMAIN_PACKAGE + "._probe"


def _run(source: str, **namespace: object):  # type: ignore[no-untyped-def]
    frame_globals: dict[str, object] = {"__name__": PROBE, **namespace}
    exec(
        source, frame_globals
    )  # noqa: S102 - the point is a frame named like a domain module
    return frame_globals["f"]  # type: ignore[no-any-return]


def test_a_file_opened_from_a_domain_frame_is_recorded(tmp_path) -> None:
    target = tmp_path / "x.txt"
    target.write_text("payload", encoding="utf-8")
    read = _run("def f(p):\n    return open(p).read()\n")
    start = purity.record_count()
    assert read(str(target)) == "payload"
    assert [event for event, _ in purity.records_since(start)] == ["open"]


def test_an_open_obtained_dynamically_is_recorded_the_same_way(tmp_path) -> None:
    target = tmp_path / "y.txt"
    target.write_text("payload", encoding="utf-8")
    # ``__builtins__`` in an exec frame is a dict, as in any module: fetch by name.
    read = _run("def f(p):\n    op = __builtins__['open']\n    return op(p).read()\n")
    start = purity.record_count()
    assert read(str(target)) == "payload"
    assert [event for event, _ in purity.records_since(start)] == ["open"]


def test_a_first_time_import_from_a_domain_frame_is_recorded_unless_allowlisted(
    tmp_path, monkeypatch
) -> None:
    """CPython raises the ``import`` audit event only when a module is loaded
    for the first time in the process; the static allowlist covers the rest."""
    (tmp_path / "purity_probe_unlisted.py").write_text("x = 1\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    load = _run(
        "def f(name):\n    module = __import__(name)\n    return module.__name__\n"
    )
    start = purity.record_count()
    assert load("purity_probe_unlisted") == "purity_probe_unlisted"
    recorded = purity.records_since(start)
    # Loading the file (and writing its cache) is part of the same offence.
    assert recorded[0] == ("import", "purity_probe_unlisted")
    assert {"import", "open"} <= {event for event, _ in recorded}


def test_a_directory_event_from_a_domain_frame_is_recorded(tmp_path) -> None:
    make = _run("import os\n\ndef f(p):\n    os.mkdir(p)\n")
    start = purity.record_count()
    make(str(tmp_path / "made"))
    assert [event for event, _ in purity.records_since(start)] == ["os.mkdir"]


def test_a_directory_listing_from_a_domain_frame_is_recorded(tmp_path) -> None:
    """R2-1: iterdir/glob raise ``os.scandir``; exists/stat raise nothing (the
    static call scan is their layer) — this probe pins the ones that do."""
    (tmp_path / "seen.txt").write_text("x", encoding="utf-8")
    lister = _run(
        "import pathlib\n"
        "\n"
        "def f(p):\n"
        "    return [q.name for q in pathlib.Path(p).iterdir()]\n"
    )
    start = purity.record_count()
    assert lister(str(tmp_path)) == ["seen.txt"]
    assert [event for event, _ in purity.records_since(start)] == ["os.scandir"]


def test_the_same_calls_from_a_test_frame_are_not_recorded(tmp_path) -> None:
    """pytest's own file traffic and the tests' fixtures are not domain code."""
    start = purity.record_count()
    target = tmp_path / "z.txt"
    target.write_text("payload", encoding="utf-8")
    assert open(target, encoding="utf-8").read() == "payload"  # noqa: SIM115
    assert purity.records_since(start) == []
