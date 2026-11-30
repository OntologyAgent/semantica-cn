"""Key identities and bootstrap (T017)."""

from __future__ import annotations

import inspect
import logging
import re
import time
from pathlib import Path

import pytest

from semantica.workbench import auth
from semantica.workbench.auth import (
    bootstrap,
    choose_iterations,
    generate_api_key,
    hash_api_key,
    identity_id_of,
    require_role,
    verify_api_key,
)
from semantica.workbench.db.connection import close_workspace, open_workspace
from semantica.workbench.db.ids import is_ulid
from semantica.workbench.domain.models import Identity, Role
from semantica.workbench.domain.roles import PRESET_NAMES, PRESET_ROLES
from semantica.workbench.repositories.audit_events import AuditEventRepository
from semantica.workbench.repositories.identities import IdentityRepository

KEY_SHAPE = re.compile(r"^wbk_[0-9A-Za-z]{26}_[A-Za-z0-9_-]{43}$")
KEY_IN_LINE = re.compile(r"wbk_[0-9A-Za-z]{26}_[A-Za-z0-9_-]{43}")


# ------------------------------------------------------------------ keys and hashes
def test_keys_have_the_documented_shape() -> None:
    key = generate_api_key("01IDENTITY0000000000000000")
    assert KEY_SHAPE.match(key) and identity_id_of(key) == "01IDENTITY0000000000000000"
    assert generate_api_key("01IDENTITY0000000000000000") != key


def test_only_a_salted_hash_is_stored_and_verification_is_constant_time() -> None:
    key = generate_api_key("01IDENTITY0000000000000000")
    stored = hash_api_key(key, iterations=1000)
    assert stored.startswith("pbkdf2_sha256$1000$") and key not in stored
    assert hash_api_key(key, iterations=1000) != stored, "a fresh salt every time"
    assert verify_api_key(key, stored)
    assert not verify_api_key(key[:-1] + ("A" if key[-1] != "A" else "B"), stored)
    assert not verify_api_key(key, "pbkdf2_sha256$1000$bad$bad")
    assert not verify_api_key(key, "md5$1$a$b") and not verify_api_key(key, "")
    # Timing cannot be observed from a test; the primitive can: the comparison
    # must go through hmac.compare_digest, never through ==.
    assert "compare_digest" in inspect.getsource(verify_api_key)


def test_one_verification_stays_under_50_ms_here() -> None:
    iterations = choose_iterations()
    key = generate_api_key("01IDENTITY0000000000000000")
    stored = hash_api_key(key, iterations=iterations)
    verify_api_key(key, stored)  # warm up
    # Best of three: a busy runner may delay one run; the cost itself does not move.
    samples = []
    for _ in range(3):
        start = time.perf_counter()
        assert verify_api_key(key, stored)
        samples.append(time.perf_counter() - start)
    elapsed = min(samples)
    assert elapsed < 0.05, (iterations, samples)
    assert elapsed > 0.01, "the budget is used, not the minimum"
    assert iterations % 20_000 == 0 and iterations >= 20_000


# ------------------------------------------------------------------ bootstrap
def _bootstrap(settings, out) -> auth.BootstrapResult:
    return bootstrap(settings, out=out)


def test_first_start_prints_three_keys_once_and_stores_only_hashes(
    settings, tmp_path: Path, capsys
) -> None:
    class Out:
        def __init__(self) -> None:
            self.lines: list[str] = []

        def write(self, text: str) -> None:
            self.lines.extend(line for line in text.splitlines() if line)

        def flush(self) -> None:
            pass

    out = Out()
    result = _bootstrap(settings, out)
    assert [identity.display_name for identity in result.created] == [
        PRESET_NAMES["modeler"],
        PRESET_NAMES["reviewer"],
        PRESET_NAMES["publisher"],
    ]
    assert len(out.lines) == 3
    for line in out.lines:
        name, identity_id, key = line.split("\t")
        assert (
            name in PRESET_NAMES.values()
            and is_ulid(identity_id)
            and KEY_SHAPE.match(key)
        )
        assert result.keys[identity_id] == key
    assert all(
        identity.is_preset and identity.roles == PRESET_ROLES[name]
        for identity, name in zip(result.created, PRESET_ROLES)
    )
    conn = open_workspace(settings.root).connect()
    try:
        rows = IdentityRepository(conn).list()
        assert len(rows) == 3
        blob = (settings.root / "workspace.db").read_bytes()
        for identity, line in zip(result.created, out.lines):
            key = line.split("\t")[2]
            assert (
                key.encode() not in blob
            ), "the plaintext key never reaches the database"
            stored = rows[[r.id for r in rows].index(identity.id)].api_key_hash
            assert stored.startswith("pbkdf2_sha256$") and verify_api_key(key, stored)
            assert identity.api_key_hash == "", "the result carries no hash either"
        assert (
            AuditEventRepository(conn).list(object_type="policy") != []
        ), "policy.loaded is audited"
    finally:
        conn.close()
    assert (settings.root / "policy" / "risk_policy.yaml").exists()
    # Second start: nothing printed, nothing created.
    again = Out()
    second = _bootstrap(settings, again)
    assert again.lines == [] and second.created == () and second.keys == {}
    assert len(IdentityRepository(open_workspace(settings.root).connect()).list()) == 3


def test_keys_are_printed_before_their_hashes_are_committed(
    settings, monkeypatch
) -> None:
    """A crash between printing and committing costs a second printing, never a
    stored hash whose key nobody saw.
    """
    printed: list[str] = []

    def crash(self, identity):
        raise RuntimeError("crash after printing")

    monkeypatch.setattr(IdentityRepository, "insert", crash)
    with pytest.raises(RuntimeError, match="crash after printing"):
        bootstrap(settings, out=_Recorder(printed))
    assert len(printed) == 3
    assert IdentityRepository(open_workspace(settings.root).connect()).count() == 0


class _Recorder:
    def __init__(self, lines: list[str]) -> None:
        self.lines = lines

    def write(self, text: str) -> None:
        self.lines.extend(line for line in text.splitlines() if line)

    def flush(self) -> None:
        pass


def test_extra_identities_from_the_workspace_file(settings) -> None:
    (settings.root / "identities.yaml").write_text(
        "identities:\n  - {display_name: 审计员, roles: [reviewer]}\n  - {display_name:"
        " 管理员, roles: [admin]}\n",
        encoding="utf-8",
    )
    out = _Recorder([])
    result = bootstrap(settings, out=out)
    names = {identity.display_name: identity for identity in result.created}
    assert set(names) == {"建模者", "评审者", "发布者", "审计员", "管理员"}
    assert names["管理员"].roles == {Role.admin} and not names["管理员"].is_preset
    assert names["建模者"].is_preset
    assert len(out.lines) == 5
    # Presets are untouched by the file; an unknown preset name in the file is just an
    # extra identity.
    (settings.root / "identities.yaml").write_text(
        "identities:\n  - {display_name: 发布者, roles: [publisher]}\n",
        encoding="utf-8",
    )
    second = bootstrap(settings, out=_Recorder([]))
    assert second.created == (), "an identity with that display name already exists"


@pytest.mark.parametrize(
    "text, message",
    [
        ("- just a list\n", "top-level"),
        ("identities: 3\n", "must be a list"),
        ("identities:\n  - {display_name: x}\n", "exactly display_name and roles"),
        ("identities:\n  - {display_name: '', roles: [admin]}\n", "non-empty string"),
        ("identities:\n  - {display_name: x, roles: []}\n", "non-empty list"),
        ("identities:\n  - {display_name: x, roles: [emperor]}\n", "emperor"),
        ("identities: []\nextra: 1\n", "nothing else"),
    ],
)
def test_a_malformed_identities_file_is_refused(
    settings, text: str, message: str
) -> None:
    (settings.root / "identities.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        bootstrap(settings, out=_Recorder([]))


# ------------------------------------------------------------------ request identity
def _client(settings, client_factory, **kwargs):
    return client_factory(settings, client_kwargs=kwargs)


def test_identity_matrix(settings, client_factory) -> None:
    result = bootstrap(settings, out=_Recorder([]))  # before the app starts
    with _client(settings, client_factory) as client:
        keys = result.keys
        publisher = next(i for i in result.created if "publisher" in i.roles)
        # 200 with the right shape
        response = client.get(
            "/api/identity", headers={"X-API-Key": keys[publisher.id]}
        )
        assert response.status_code == 200
        assert response.json() == {
            "id": publisher.id,
            "display_name": publisher.display_name,
            "roles": ["publisher", "reviewer"],
            "assurance": "local",
        }
        # 401 without a key, with a wrong key, with a malformed key
        assert client.get("/api/identity").status_code == 401
        assert (
            client.get("/api/identity", headers={"X-API-Key": "nope"}).status_code
            == 401
        )
        wrong = keys[publisher.id][:-1] + (
            "A" if keys[publisher.id][-1] != "A" else "B"
        )
        assert (
            client.get("/api/identity", headers={"X-API-Key": wrong}).status_code == 401
        )
        other = generate_api_key(publisher.id)  # right identity, unknown key
        assert (
            client.get("/api/identity", headers={"X-API-Key": other}).status_code == 401
        )
        conn = open_workspace(settings.root).connect()
        try:
            actions = {
                event.action for event in AuditEventRepository(conn).list(limit=1000)
            }
            assert actions == {
                "policy.loaded"
            }, "policy loads only: failures are never audited"
        finally:
            conn.close()


def test_identity_is_503_before_any_identity_exists(settings, client_factory) -> None:
    """A workspace whose identities table is empty serves nothing: fail-closed."""
    with _client(settings, client_factory) as client:
        conn = open_workspace(settings.root).connect()
        with conn:
            pass
        # the app's own bootstrap already created presets; empty the table to simulate a
        # fresh, un-bootstrapped DB
        from semantica.workbench.db.connection import immediate

        with immediate(conn):
            conn.execute("DELETE FROM identities")
        before = AuditEventRepository(conn).count()
        response = client.get(
            "/api/identity",
            headers={"X-API-Key": generate_api_key("01IDENTITY0000000000000000")},
        )
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "IDENTITY_NOT_CONFIGURED"
        # Health reports the same fact through the real module (WP01's wiring contract).
        assert client.get("/api/health").json()["identity_configured"] is False
        assert AuditEventRepository(conn).count() == before, "a 503 is not audited"
        conn.close()


def test_an_identity_without_roles_is_403(settings, client_factory) -> None:
    result = bootstrap(settings, out=_Recorder([]))
    with _client(settings, client_factory) as client:
        conn = open_workspace(settings.root).connect()
        modeler = next(i for i in result.created if i.display_name == "建模者")
        from semantica.workbench.db.connection import immediate

        with immediate(conn):
            conn.execute(
                "UPDATE identities SET roles = '[]' WHERE id = ?", (modeler.id,)
            )
        before = AuditEventRepository(conn).count()
        response = client.get(
            "/api/identity", headers={"X-API-Key": result.keys[modeler.id]}
        )
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "FORBIDDEN_ROLE"
        assert AuditEventRepository(conn).count() == before, "a 403 is not audited"
        conn.close()


def test_denials_are_logged_throttled_and_never_contain_the_key(
    settings, client_factory, caplog, monkeypatch
) -> None:
    monkeypatch.setattr(auth, "_denials", auth.ThrottledLog())  # fresh window
    with _client(settings, client_factory, raise_server_exceptions=False) as client:
        caplog.clear()
        with caplog.at_level(logging.WARNING, logger="semantica.workbench.auth"):
            for _ in range(5):
                client.get("/api/identity", headers={"X-API-Key": "wbk_wrong_wrong"})
        warnings = [r for r in caplog.records if r.name == "semantica.workbench.auth"]
        assert len(warnings) == 1, "one line per source per ten seconds"
        assert "wbk_wrong_wrong" not in caplog.text


def test_role_dependencies(settings, client_factory) -> None:
    from fastapi import Depends

    result = bootstrap(settings, out=_Recorder([]))
    with _client(settings, client_factory) as client:
        modeler = next(i for i in result.created if i.display_name == "建模者")
        reviewer = next(i for i in result.created if i.display_name == "评审者")

        def publisher_only(
            identity: Identity = Depends(require_role("publisher")),
        ) -> dict:
            return {"ok": True}

        client.app.add_api_route("/api/__publisher", publisher_only)
        assert (
            client.get(
                "/api/__publisher", headers={"X-API-Key": result.keys[reviewer.id]}
            ).status_code
            == 403
        )
        assert (
            client.get(
                "/api/__publisher", headers={"X-API-Key": result.keys[modeler.id]}
            ).status_code
            == 403
        )
        publisher = next(i for i in result.created if i.display_name == "发布者")
        assert client.get(
            "/api/__publisher", headers={"X-API-Key": result.keys[publisher.id]}
        ).json() == {"ok": True}


def test_the_bootstrap_hook_runs_at_startup_and_prints_to_stdout(
    settings, client_factory, capsys
) -> None:
    """The app's startup hook bootstraps; the keys go to the process stdout
    (captured by the quiet test client, which stands in for a real terminal).
    """
    client = client_factory(settings)
    with client:
        pass
    lines = [
        line
        for line in client.boot_output.getvalue().splitlines()
        if KEY_IN_LINE.search(line)
    ]
    assert len(lines) == 3, client.boot_output.getvalue()
    assert capsys.readouterr().out == "", "nothing leaks past the capture"


# ------------------------------ health wiring (review B1)
def test_health_flips_identity_configured_across_a_bootstrap_with_the_real_module(
    settings, client_factory
) -> None:
    """WP01's contract: auth.is_configured(settings) -> bool, read by /api/health."""
    from semantica.workbench.app import identity_configured

    assert auth.is_configured(settings) is False, "nothing is open yet"
    assert identity_configured(settings) is False
    assert hasattr(auth, "is_configured") and callable(auth.is_configured)

    result = bootstrap(settings, out=_Recorder([]))
    assert len(result.created) == 3
    assert auth.is_configured(settings) is True
    assert identity_configured(settings) is True

    with _client(settings, client_factory) as client:
        assert client.get("/api/health").json()["identity_configured"] is True
        conn = open_workspace(settings.root).connect()
        try:
            # The other direction: an emptied table is reported, not assumed.
            with auth.immediate(conn):
                conn.execute("DELETE FROM identities")
            assert client.get("/api/health").json()["identity_configured"] is False
        finally:
            conn.close()


def test_is_configured_never_bootstraps_and_fails_closed(settings) -> None:
    assert auth.is_configured(settings) is False
    conn = open_workspace(settings.root).connect()  # opening is not configuring
    try:
        assert IdentityRepository(conn).count() == 0
        assert auth.is_configured(settings) is False, "no identity, no claim"
    finally:
        conn.close()
    close_workspace(settings)
    assert auth.is_configured(settings) is False, "a closed workspace is not configured"


# ------------------------------ policy file (review N1, N8, N10, N12)
def test_an_edited_workspace_policy_is_not_overwritten_by_a_later_start(
    settings, tmp_path: Path
) -> None:
    bootstrap(settings, out=_Recorder([]))
    policy_path = settings.root / auth.POLICY_RELPATH
    edited = policy_path.read_text(encoding="utf-8").replace(
        "approval_timeout_minutes: 15", "approval_timeout_minutes: 42"
    )
    assert edited != policy_path.read_text(encoding="utf-8")
    policy_path.write_text(edited, encoding="utf-8")

    bootstrap(settings, out=_Recorder([]))  # second start
    assert policy_path.read_text(encoding="utf-8") == edited
    assert auth.policy_watcher(settings).loaded.defaults.approval_timeout_minutes == 42


def test_the_policy_watcher_outlives_bootstrap_and_audits_through_its_own_connection(
    settings,
) -> None:
    result = bootstrap(settings, out=_Recorder([]))
    watcher = auth.policy_watcher(settings)
    assert watcher is result.watcher and watcher is not None
    assert watcher.loaded.path == str(settings.root / auth.POLICY_RELPATH)

    policy_path = settings.root / auth.POLICY_RELPATH
    policy_path.write_text(
        policy_path.read_text(encoding="utf-8").replace(
            "approval_timeout_minutes: 15", "approval_timeout_minutes: 30"
        ),
        encoding="utf-8",
    )
    current = watcher.current()  # bootstrap's connection is long closed
    assert current.defaults.approval_timeout_minutes == 30
    assert current.path == str(policy_path)
    conn = open_workspace(settings.root).connect()
    try:
        rows = [
            (e.action, e.outcome)
            for e in AuditEventRepository(conn).list(limit=1000)
            if e.action == auth.POLICY_CHANGED
        ]
    finally:
        conn.close()
    assert rows == [("policy.changed_on_disk", "allowed")]


def test_an_unreadable_policy_file_keeps_the_policy_and_is_audited_once(
    settings,
) -> None:
    bootstrap(settings, out=_Recorder([]))
    watcher = auth.policy_watcher(settings)
    policy_path = settings.root / auth.POLICY_RELPATH
    policy_path.unlink()
    kept = watcher.loaded
    assert watcher.current() is kept
    assert watcher.current() is kept  # one audit row per outage, not per call
    conn = open_workspace(settings.root).connect()
    try:
        rows = [
            (e.action, e.outcome, e.detail.get("error"))
            for e in AuditEventRepository(conn).list(limit=1000)
            if e.action == auth.POLICY_CHANGED
        ]
    finally:
        conn.close()
    assert rows == [
        ("policy.changed_on_disk", "error", "unreadable: FileNotFoundError")
    ]


def test_a_partial_policy_copy_is_never_left_behind(settings) -> None:
    """The first-start copy goes through a staging file: no truncated policy to load."""
    bootstrap(settings, out=_Recorder([]))
    leftovers = [
        p.name
        for p in (settings.root / "policy").iterdir()
        if p.name != auth.POLICY_RELPATH.name
    ]
    assert leftovers == []


def test_a_duplicate_key_in_identities_yaml_is_refused(settings: Path) -> None:
    path = settings.root / auth.IDENTITIES_RELPATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "identities:\n"
        "  - display_name: 审计员\n"
        "    roles: [reviewer]\n"
        "    roles: [admin]\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="identities.yaml"):
        auth.extra_identities(path)


def test_an_unreadable_identities_file_is_a_value_error(settings: Path) -> None:
    directory = settings.root / auth.IDENTITIES_RELPATH
    directory.mkdir(parents=True)  # a directory where the file should be
    with pytest.raises(ValueError, match="cannot be read"):
        auth.extra_identities(directory)


def test_an_interrupted_policy_copy_leaves_no_policy_and_the_next_start_repairs(
    settings, monkeypatch
) -> None:
    """Round-2 R2-2: the first-start copy is staging-write + os.replace. A
    crash between the two must leave no policy file (a truncated one would
    make every later start fail); the next start copies again. Discriminates
    against a plain copyfile: patching os.replace does not touch that path, so
    a non-atomic implementation lets bootstrap succeed and this test fail."""
    import os as os_module

    def interrupted(src, dst, *args, **kwargs):
        raise RuntimeError("interrupted mid-copy")

    monkeypatch.setattr(os_module, "replace", interrupted)
    with pytest.raises(RuntimeError, match="interrupted"):
        bootstrap(settings, out=_Recorder([]))
    monkeypatch.undo()
    assert not (settings.root / auth.POLICY_RELPATH).exists(), "no truncated policy"
    bootstrap(settings, out=_Recorder([]))  # the next start repairs
    assert (settings.root / auth.POLICY_RELPATH).exists()
    assert auth.policy_watcher(settings).loaded is not None
