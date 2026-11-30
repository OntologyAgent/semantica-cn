"""The catalog contract against the renderer's registry (T027) and the golden
samples."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

from semantica.workbench.a2ui.consistency import (
    LANGUAGES,
    MISSING_IMPL_TYPE,
    check_catalog,
    default_registry_path,
    export_golden,
    load_registry,
)
from semantica.workbench.a2ui.core import (
    CATALOG_ID,
    PROTOCOL_VERSION,
    catalog_sha256,
)
from semantica.workbench.a2ui.loader import load_catalog

GOLDEN = Path(__file__).resolve().parent / "golden" / "base"
SAMPLE_FILES = (
    "catalog.json",
    "catalog.sha256",
    "handwritten-card.json",
    "reconnect.json",
    "duplicate-create.json",
    "missing-impl.json",
)
#: What the samples use from the Basic Catalog; the registry must provide each.
SAMPLE_BASIC = {"Card", "Column", "Text", "Divider"}


@pytest.fixture(scope="module")
def merged() -> dict:
    return load_catalog()


@pytest.fixture(scope="module")
def registry() -> dict:
    return load_registry()


# ------------------------------------------------------------------ the contract holds
def test_the_registry_is_the_machine_readable_list_the_frontend_test_also_checks() -> (
    None
):
    data = load_registry()
    assert set(data) == {"basic", "components", "functions"}
    assert len(data["basic"]) == 18, "the installed Basic Catalog has 18 components"
    assert SAMPLE_BASIC <= set(data["basic"])
    assert data["components"] == [], "WP05 ships no domain card; WP11 appends them"
    assert sorted(data["functions"]) == [
        "copyText",
        "formatBytes",
        "formatIri",
        "formatTimestamp",
        "openEvidence",
        "truncateMiddle",
    ]
    assert default_registry_path().name == "registry.json"
    assert MISSING_IMPL_TYPE not in data["basic"] + data["components"]


def test_the_shipped_catalog_satisfies_the_contract(merged, registry) -> None:
    assert check_catalog(merged, registry) == []
    assert (
        merged["catalogId"] == CATALOG_ID
        and merged["protocolVersion"] == PROTOCOL_VERSION
    )
    assert [f["name"] for f in merged["functions"]] == sorted(registry["functions"])
    assert set(merged["messages"]) and all(
        set(v) == set(LANGUAGES) for v in merged["messages"].values()
    )


# ------------------------------------------------- the check is not vacuous
def _with_component(merged: dict, name: str, **extra) -> dict:
    mutated = copy.deepcopy(merged)
    mutated["components"].append(
        {
            "name": name,
            "type": "object",
            "properties": {"component": {"const": name}},
            **extra,
        }
    )
    return mutated


def test_a_component_without_an_implementation_is_reported(merged, registry) -> None:
    mutated = _with_component(merged, "GhostCard")
    problems = check_catalog(mutated, registry)
    assert problems == ["component GhostCard is declared but not implemented"]


def test_an_implementation_of_nothing_is_an_orphan(merged, registry) -> None:
    orphan = {**registry, "components": ["LonelyCard"]}
    assert check_catalog(merged, orphan) == [
        "implementation LonelyCard has no catalog component (orphan)"
    ]


def test_allowed_lists_must_reference_components_that_exist(merged, registry) -> None:
    known = _with_component(
        merged, "GhostCard", allowedParents=["Column"], allowedChildren=["Text"]
    )
    assert check_catalog(known, {**registry, "components": ["GhostCard"]}) == []
    dangling = _with_component(merged, "GhostCard", allowedParents=["Nowhere"])
    assert check_catalog(dangling, {**registry, "components": ["GhostCard"]}) == [
        "component GhostCard: allowedParents references Nowhere, which no "
        "catalog declares"
    ]
    child = _with_component(merged, "GhostCard", allowedChildren=["Ghost"])
    assert (
        "component GhostCard: allowedChildren references Ghost, which no "
        "catalog declares"
        in check_catalog(child, {**registry, "components": ["GhostCard"]})
    )
    empty = _with_component(merged, "GhostCard", allowedParents=[])
    assert (
        "component GhostCard: an empty allowed list allows nothing; omit it instead"
        in check_catalog(empty, {**registry, "components": ["GhostCard"]})
    )


def test_functions_and_messages_are_checked_too(merged, registry) -> None:
    fewer = {
        **registry,
        "functions": [f for f in registry["functions"] if f != "copyText"],
    }
    assert "function copyText is declared but not implemented" in check_catalog(
        merged, fewer
    )
    more = {**registry, "functions": [*registry["functions"], "vanish"]}
    assert (
        "function implementation vanish has no catalog entry (orphan)"
        in check_catalog(merged, more)
    )
    missing_zh = copy.deepcopy(merged)
    missing_zh["messages"]["a2ui.card.copy"] = {"en": "Copy"}
    wrong_ns = copy.deepcopy(merged)
    wrong_ns["messages"]["card.copy"] = {"en": "c", "zh": "复"}
    blank = copy.deepcopy(merged)
    blank_zh = {"en": "Copy", "zh": "  "}
    blank["messages"]["a2ui.card.copy"] = blank_zh
    problems = (
        check_catalog(missing_zh, registry)
        + check_catalog(wrong_ns, registry)
        + check_catalog(blank, registry)
    )
    assert "message a2ui.card.copy: zh text is missing or empty" in problems
    assert "message card.copy: ids live under the a2ui.* namespace" in problems
    assert problems.count("message a2ui.card.copy: zh text is missing or empty") == 2


def test_a_malformed_registry_is_refused(tmp_path: Path) -> None:
    bad = tmp_path / "registry.json"
    for text in (
        '{"basic": []}',
        '{"basic": ["A", "A"], "components": [], "functions": []}',
        '{"basic": [1], "components": [], "functions": []}',
    ):
        bad.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError):
            load_registry(bad)


# ------------------------------------------------------------------ golden samples
def test_the_golden_snapshot_is_the_live_catalog(merged) -> None:
    assert (GOLDEN / "catalog.json").read_bytes() == json.dumps(
        merged, ensure_ascii=False, indent=2
    ).encode("utf-8") + b"\n"
    assert (GOLDEN / "catalog.sha256").read_text(
        encoding="utf-8"
    ).strip() == catalog_sha256(merged)
    assert re.fullmatch(
        r"[0-9a-f]{64}", (GOLDEN / "catalog.sha256").read_text().strip()
    )


def test_every_sample_file_exists_and_reexporting_reproduces_it(
    tmp_path: Path, merged
) -> None:
    for name in SAMPLE_FILES:
        assert (GOLDEN / name).is_file(), name
    written = export_golden(tmp_path, merged)
    for key, path in written.items():
        assert path.read_bytes() == (GOLDEN / path.name).read_bytes(), path.name


def test_sample_shapes(merged) -> None:
    card = json.loads((GOLDEN / "handwritten-card.json").read_text(encoding="utf-8"))
    assert card["surfaceId"] == "dev-card"
    kinds = [k for m in card["messages"] for k in m if k != "version"]
    assert kinds == ["createSurface", "updateComponents", "updateDataModel"]
    assert {m["version"] for m in card["messages"]} == {"1.0"}
    used = {
        c["component"] for c in card["messages"][1]["updateComponents"]["components"]
    }
    assert used == SAMPLE_BASIC
    assert "示例数据" in json.dumps(card, ensure_ascii=False)

    reconnect = json.loads((GOLDEN / "reconnect.json").read_text(encoding="utf-8"))
    assert [k for m in reconnect["reconnect"] for k in m if k != "version"] == [
        "updateDataModel"
    ]

    duplicate = json.loads(
        (GOLDEN / "duplicate-create.json").read_text(encoding="utf-8")
    )
    assert [k for m in duplicate["messages"] for k in m if k != "version"] == [
        "createSurface",
        "createSurface",
    ]

    missing = json.loads((GOLDEN / "missing-impl.json").read_text(encoding="utf-8"))
    assert missing["unknownType"] == MISSING_IMPL_TYPE
    assert MISSING_IMPL_TYPE in {
        c["component"] for c in missing["messages"][1]["updateComponents"]["components"]
    }
    assert MISSING_IMPL_TYPE not in merged and MISSING_IMPL_TYPE not in json.dumps(
        merged
    )


def test_live_hash_matches_golden_even_when_cards_are_added_elsewhere(
    merged, tmp_path: Path
) -> None:
    """The hash is of the merged result: a card file changes it, never the rule."""
    (tmp_path / "a2ui" / "cards").mkdir(parents=True)
    source = Path(load_catalog.__globals__["default_root"]()) / "a2ui" / "catalog.json"
    (tmp_path / "a2ui" / "catalog.json").write_bytes(source.read_bytes())
    (tmp_path / "a2ui" / "cards" / "one.json").write_text(
        json.dumps(
            {
                "components": {
                    "OneCard": {
                        "type": "object",
                        "properties": {"component": {"const": "OneCard"}},
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    with_card = load_catalog(tmp_path)
    assert catalog_sha256(with_card) != catalog_sha256(merged)
    assert check_catalog(with_card, load_registry()) == [
        "component OneCard is declared but not implemented"
    ]
