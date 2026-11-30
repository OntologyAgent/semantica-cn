"""A2UI catalog: merge rule, canonical form, hash and message builders (T024)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from semantica.workbench.a2ui import core
from semantica.workbench.a2ui.core import (
    BASIC_CATALOG_ID,
    CATALOG_ID,
    PROTOCOL_VERSION,
    CatalogError,
    binding,
    canonical_form,
    catalog_sha256,
    create_surface,
    handwritten_card_messages,
    merge_documents,
    update_components,
    update_data_model,
)
from semantica.workbench.a2ui.loader import default_root, load_catalog
from semantica.workbench.db.hashing import canonical_json

HEX64 = re.compile(r"^[0-9a-f]{64}$")
GOLDEN_DIR = Path(__file__).resolve().parent / "golden" / "base"
FORBIDDEN = ("theme", "beginStreamingUpdate", "surfaceUpdate")


def _card(name: str, extra: dict | None = None) -> dict:
    return {
        "components": {
            name: {
                "type": "object",
                "properties": {"component": {"const": name}, "x": {"type": "string"}},
                "required": ["component"],
                **(extra or {}),
            }
        }
    }


# ------------------------------------------------------------------ merge rule
def test_the_merge_does_not_depend_on_the_order_the_files_are_written() -> None:
    a = ("cards/a.json", _card("Alpha"))
    b = ("cards/b.json", _card("Beta"))
    forward = merge_documents([a, b])
    backward = merge_documents([b, a])
    assert forward == backward
    assert [c["name"] for c in forward["components"]] == ["Alpha", "Beta"]
    assert catalog_sha256(forward) == catalog_sha256(backward)


def test_a_name_declared_twice_is_an_error_naming_both_files() -> None:
    with pytest.raises(
        CatalogError, match=r"cards/b\.json\.components\.Alpha.*a\.json"
    ):
        merge_documents(
            [("cards/a.json", _card("Alpha")), ("cards/b.json", _card("Alpha"))]
        )
    two = {
        "functions": {
            "dup": {"type": "object", "properties": {"@call": {"const": "dup"}}}
        }
    }
    with pytest.raises(CatalogError, match=r"functions\.dup: already declared"):
        merge_documents([("a.json", two), ("b.json", two)])
    messages = {"messages": {"a2ui.x": {"en": "a", "zh": "b"}}}
    with pytest.raises(CatalogError, match=r"messages\.a2ui\.x: already declared"):
        merge_documents([("a.json", messages), ("b.json", messages)])


def test_a_definition_must_name_itself_in_its_component_key() -> None:
    wrong = {
        "components": {
            "Alpha": {"type": "object", "properties": {"component": {"const": "Other"}}}
        }
    }
    with pytest.raises(CatalogError, match="const must be 'Alpha'"):
        merge_documents([("a.json", wrong)])
    fn = {
        "functions": {"f": {"type": "object", "properties": {"@call": {"const": "g"}}}}
    }
    with pytest.raises(CatalogError, match="@call"):
        merge_documents([("a.json", fn)])


def test_identity_and_version_come_from_the_catalog_and_must_agree() -> None:
    merged = merge_documents(
        [("catalog.json", {"catalogId": CATALOG_ID, "protocolVersion": "1.0"})]
    )
    assert (
        merged["catalogId"] == CATALOG_ID
        and merged["protocolVersion"] == PROTOCOL_VERSION
    )
    with pytest.raises(CatalogError, match="protocolVersion"):
        merge_documents([("cards/x.json", {"protocolVersion": "0.9"})])
    with pytest.raises(CatalogError, match="catalogId"):
        merge_documents([("cards/x.json", {"catalogId": "https://elsewhere.test/c"})])
    with pytest.raises(CatalogError, match="unknown top-level keys"):
        merge_documents([("cards/x.json", {"riskLevels": {}})])


def test_without_cards_the_merged_catalog_is_catalog_json_itself(
    tmp_path: Path,
) -> None:
    package = load_catalog()
    (tmp_path / "a2ui").mkdir()
    source = default_root() / "a2ui" / "catalog.json"
    (tmp_path / "a2ui" / "catalog.json").write_bytes(source.read_bytes())
    assert load_catalog(tmp_path) == package
    assert not (default_root() / "a2ui" / "cards").exists(), "WP05 ships no card files"


def test_cards_are_merged_in_file_name_order_and_a_card_needs_no_identity(
    tmp_path: Path,
) -> None:
    (tmp_path / "a2ui" / "cards").mkdir(parents=True)
    (tmp_path / "a2ui" / "catalog.json").write_bytes(
        (default_root() / "a2ui" / "catalog.json").read_bytes()
    )
    (tmp_path / "a2ui" / "cards" / "zeta.json").write_text(
        json.dumps(_card("Zeta")), encoding="utf-8"
    )
    (tmp_path / "a2ui" / "cards" / "alpha.json").write_text(
        json.dumps(_card("Alpha")), encoding="utf-8"
    )
    merged = load_catalog(tmp_path)
    assert [c["name"] for c in merged["components"]] == ["Alpha", "Zeta"]


def test_a_missing_or_malformed_catalog_file_is_a_catalog_error(tmp_path: Path) -> None:
    with pytest.raises(CatalogError, match="missing"):
        load_catalog(tmp_path)
    (tmp_path / "a2ui").mkdir()
    (tmp_path / "a2ui" / "catalog.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(CatalogError, match="catalog.json"):
        load_catalog(tmp_path)
    (tmp_path / "a2ui" / "catalog.json").write_text("[1]", encoding="utf-8")
    with pytest.raises(CatalogError, match="JSON object"):
        load_catalog(tmp_path)


# ---------------------------------------------------- canonical form and hash
def test_canonical_json_ignores_key_insertion_order_so_the_hash_does() -> None:
    one = _card("Alpha", {"allowedParents": ["Column"], "allowedChildren": ["Text"]})
    two = {"components": {"Alpha": {**one["components"]["Alpha"]}}}
    two["components"]["Alpha"] = {
        "allowedChildren": ["Text"],
        "required": ["component"],
        "properties": one["components"]["Alpha"]["properties"],
        "allowedParents": ["Column"],
        "type": "object",
    }
    assert canonical_form(merge_documents([("a", one)])) == canonical_form(
        merge_documents([("a", two)])
    )
    assert canonical_form(merge_documents([("a", one)])) == canonical_json(
        merge_documents([("a", one)])
    )


def test_the_hash_is_64_hex_of_the_merged_result_only() -> None:
    merged = merge_documents([("a", _card("Alpha"))])
    digest = catalog_sha256(merged)
    assert HEX64.match(digest)
    assert digest == catalog_sha256(merge_documents([("z", _card("Alpha"))]))
    assert digest != catalog_sha256(
        merge_documents([("a", _card("Alpha")), ("b", _card("Beta"))])
    )
    assert digest == hashlib.sha256(canonical_form(merged)).hexdigest()


# ------------------------------------------------------------------ message builders
def test_builders_write_v1_0_messages_with_path_bindings_and_nothing_forbidden() -> (
    None
):
    batch = handwritten_card_messages()
    assert [m["version"] for m in batch] == ["1.0"] * len(batch)
    assert batch[0]["createSurface"] == {
        "surfaceId": "dev-card",
        "catalogId": BASIC_CATALOG_ID,
    }
    kinds = [k for m in batch for k in m if k != "version"]
    assert kinds == ["createSurface", "updateComponents", "updateDataModel"]
    flat = json.dumps(batch, ensure_ascii=False)
    for forbidden in FORBIDDEN:
        assert forbidden not in flat
    assert binding("/title") == {"@path": "/title"}
    with pytest.raises(ValueError):
        binding("title")
    assert PROTOCOL_VERSION == "1.0" and CATALOG_ID.endswith("/ontology-workbench/v1")
    used = {c["component"] for c in batch[1]["updateComponents"]["components"]}
    assert used == {"Column", "Card", "Text", "Divider"}


def test_builders_refuse_empty_or_relative_input() -> None:
    with pytest.raises(ValueError):
        create_surface("")
    with pytest.raises(ValueError):
        update_components("s", [])
    with pytest.raises(ValueError):
        update_data_model("s", "relative", 1)
    assert core.component("id", "Text", text="x") == {
        "id": "id",
        "component": "Text",
        "text": "x",
    }
    with pytest.raises(ValueError):
        core.component("", "Text")


# ------------------------------------------------- tricky document (review R2)
def test_the_tricky_document_hashes_the_same_on_both_sides() -> None:
    """The fixture exercises every place Python's and Node's canonical JSON
    could disagree; the digest the Node mirror computes (tests/a2ui/hash.test.ts
    on the same file) is pinned next to it."""
    from semantica.workbench.a2ui.consistency import (
        TRICKY_DOCUMENT,
        tricky_document_sha256,
    )

    golden = json.loads(
        (GOLDEN_DIR / "tricky-document.json").read_text(encoding="utf-8")
    )
    assert golden == TRICKY_DOCUMENT, "the shipped fixture is the exported one"
    digest = tricky_document_sha256()
    assert digest == (GOLDEN_DIR / "tricky-document.sha256").read_text().strip()
    # Re-merging the file on disk (as a card) reproduces the digest.
    assert catalog_sha256(merge_documents([("cards/tricky.json", golden)])) == digest
    assert "👨‍👩‍👧‍👦" in json.dumps(
        golden, ensure_ascii=False
    ), "astral characters are in the fixture"
    assert set(golden["components"]["Tricky"]["properties"]) >= {
        "10",
        "9",
        "1",
        "A",
        "a",
        "名前",
        "名",
    }


def test_values_neither_side_can_reproduce_are_refused_with_a_location() -> None:
    from semantica.workbench.a2ui.core import MAX_SAFE_INTEGER

    def doc(value: object) -> dict:
        return _card("Alpha", {"x": value})

    for value in (1.0, 0.0, -0.0, 1e16, 1e-7, float("nan")):
        with pytest.raises(CatalogError, match=r"non-integer number") as info:
            merge_documents([("cards/x.json", doc(value))])
        assert "cards/x.json.components.Alpha.x" in str(info.value)
    with pytest.raises(CatalogError, match="beyond 2\\^53-1"):
        merge_documents([("cards/x.json", doc(MAX_SAFE_INTEGER + 1))])
    with pytest.raises(CatalogError, match="beyond 2\\^53-1"):
        merge_documents([("cards/x.json", doc(-MAX_SAFE_INTEGER - 1))])
    with pytest.raises(CatalogError, match="lone surrogate"):
        merge_documents([("cards/x.json", doc("bad \ud800 here"))])
    with pytest.raises(CatalogError, match="lone surrogate in key"):
        merge_documents([("cards/x.json", _card("Alpha", {"bad\udcff": 1}))])
    # Boundaries and astral characters are fine: Python keeps them as written.
    merged = merge_documents(
        [
            (
                "cards/x.json",
                {
                    "components": {
                        "Alpha": {
                            "type": "object",
                            "properties": {
                                "component": {"const": "Alpha"},
                                "10": MAX_SAFE_INTEGER,
                                "9": -MAX_SAFE_INTEGER,
                                "1": True,
                            },
                        }
                    },
                    "messages": {"a2ui.x": {"en": "é 👨‍👩‍👧‍👦", "zh": "中"}},
                },
            )
        ]
    )
    # The canonical bytes put integer-like keys in string order, as Python sorts them.
    text = canonical_form(merged).decode("utf-8")
    # digit keys sort as strings ("1" < "10" < "9"), before "component"
    assert (
        text.index('"1":true')
        < text.index('"10":9007199254740991')
        < text.index('"9":-9007199254740991')
        < text.index('"component"')
    )
    assert catalog_sha256(merged) == hashlib.sha256(canonical_form(merged)).hexdigest()


def test_a_float_inside_a_card_file_is_refused_at_load_time(tmp_path: Path) -> None:
    (tmp_path / "a2ui" / "cards").mkdir(parents=True)
    (tmp_path / "a2ui" / "catalog.json").write_bytes(
        (default_root() / "a2ui" / "catalog.json").read_bytes()
    )
    (tmp_path / "a2ui" / "cards" / "one.json").write_text(
        json.dumps(
            {
                "components": {
                    "OneCard": {
                        "type": "object",
                        "properties": {
                            "component": {"const": "OneCard"},
                            "minimum": 1.0,
                        },
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(
        CatalogError,
        match=r"cards/one\.json\.components\.OneCard\.properties\.minimum: non-integer",
    ):
        load_catalog(tmp_path)
