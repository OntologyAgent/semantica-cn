"""Constants, the merge rule, the catalog hash and the v1.0 message builders.

Everything here is pure: no I/O (the loader reads files), no database. The
merge rule and the canonical form are duplicated once, deliberately, in the
frontend build (``workbench/scripts/support/a2ui-catalog.mjs``); the hash
cross-check tests on both sides fail when the two drift.

Protocol spellings come from the installed ``@a2ui/web_core`` 0.16.1 type
declarations and its own basic catalog document, not from memory:

* ``ProtocolVersion`` for 1.0 is the literal ``"1.0"`` (``SpecVersion.V1_0``).
* Messages carry ``version`` and one operation key (``createSurface``,
  ``updateComponents``, ``updateDataModel``).
* Bindings are ``{"@path": ...}``; ``beginStreamingUpdate``, ``surfaceUpdate``
  and ``theme`` are never written.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from semantica.workbench.db.hashing import canonical_json, sha256_hex

#: Identity of the domain catalog (contracts/a2ui-catalog.md).
CATALOG_ID = "https://semantica.dev/a2ui/ontology-workbench/v1"
#: The only protocol version this workbench speaks (C-002).
PROTOCOL_VERSION = "1.0"
#: The official Basic Catalog of the installed ``@a2ui/web_core``; surfaces name it.
BASIC_CATALOG_ID = "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"

CATALOG_RELPATH = Path("a2ui") / "catalog.json"
CARDS_RELPATH = Path("a2ui") / "cards"

#: Keys a catalog document may carry at the top level. The first five are the
#: document fields ``Catalog.toJson`` of the installed package writes; the rest
#: are this workbench's.
_DOCUMENT_KEYS = frozenset(
    {
        "$schema",
        "$id",
        "title",
        "description",
        "instructions",
        "catalogId",
        "protocolVersion",
    }
)
_MERGED_KEYS = ("components", "functions", "messages")
_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")
_MESSAGE_ID = re.compile(r"^[a-z][A-Za-z0-9]*(\.[a-z][A-Za-z0-9]*)+$")
#: Integers beyond this lose precision in the frontend's JSON.parse.
MAX_SAFE_INTEGER = 2**53 - 1


class CatalogError(ValueError):
    """The catalog files do not form a valid catalog; the message names the spot."""


def _check_json_value(where: str, value: Any) -> None:
    """Refuse values whose canonical JSON the frontend could not reproduce.

    The catalog hash is computed on both sides (Python here, the Node build
    mirror in ``workbench/scripts/support/a2ui-catalog.mjs``); these values
    serialize differently there: non-integer numbers (``1.0``, ``1e16``),
    integers beyond 2^53-1 (``JSON.parse`` loses precision) and strings or
    object keys with a lone surrogate. Refusing them keeps the two hashes
    equal by construction.
    """
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, int):
        if abs(value) > MAX_SAFE_INTEGER:
            raise CatalogError(f"{where}: integer {value} is beyond 2^53-1")
        return
    if isinstance(value, float):
        raise CatalogError(
            f"{where}: non-integer number {value!r} cannot be hashed on both sides"
        )
    if isinstance(value, str):
        if any("\ud800" <= ch <= "\udfff" for ch in value):
            raise CatalogError(f"{where}: lone surrogate in string")
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _check_json_value(f"{where}[{index}]", item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if any("\ud800" <= ch <= "\udfff" for ch in key):
                raise CatalogError(f"{where}: lone surrogate in key")
            _check_json_value(f"{where}.{key}", item)
        return
    raise CatalogError(f"{where}: unsupported value of type {type(value).__name__}")


# ------------------------------------------------------------------ merge rule
def _check_mapping(where: str, value: Any) -> dict:
    if not isinstance(value, dict):
        raise CatalogError(f"{where}: must be a mapping")
    return value


def _check_definition(
    where: str, name: str, definition: Any, *, component: bool
) -> None:
    if not _NAME.match(name):
        raise CatalogError(f"{where}: {name!r} is not a valid name")
    body = _check_mapping(f"{where}.{name}", definition)
    properties = _check_mapping(f"{where}.{name}.properties", body.get("properties"))
    key, const = ("component", name) if component else ("@call", name)
    if properties.get(key, {}).get("const") != const:
        raise CatalogError(f"{where}.{name}: properties.{key}.const must be {const!r}")


def merge_documents(documents: Iterable[tuple[str, dict]]) -> dict:
    """Merge catalog documents, in the order given, into the canonical form.

    The result never depends on file order: maps are keyed by name and the
    arrays are sorted by it. A name declared twice is an error, never a
    silent override. ``catalogId`` and ``protocolVersion`` come from the first
    document that declares them and must agree wherever declared.

    Returns:
        ``{catalogId, protocolVersion, components: [...], functions: [...],
        messages: {...}}`` with every component and function carrying its
        ``name`` (the shape ``GET /api/a2ui/catalog`` serves).

    Raises:
        CatalogError: On a malformed document, a disagreement on the catalog
            identity or version, or a duplicate name.

    """
    merged: dict[str, Any] = {
        "catalogId": CATALOG_ID,
        "protocolVersion": PROTOCOL_VERSION,
        "components": {},
        "functions": {},
        "messages": {},
    }
    seen: dict[str, dict[str, str]] = {
        "components": {},
        "functions": {},
        "messages": {},
    }
    for where, document in documents:
        doc = _check_mapping(where, document)
        unknown = sorted(set(doc) - _DOCUMENT_KEYS - set(_MERGED_KEYS))
        if unknown:
            raise CatalogError(f"{where}: unknown top-level keys {unknown}")
        for key in ("catalogId", "protocolVersion"):
            if key in doc and doc[key] != merged[key]:
                raise CatalogError(
                    f"{where}: {key} is {doc[key]!r}, the catalog says {merged[key]!r}"
                )
        _check_json_value(where, doc)
        for key in _MERGED_KEYS:
            section = _check_mapping(f"{where}.{key}", doc.get(key, {}))
            for name, definition in section.items():
                if name in seen[key]:
                    raise CatalogError(
                        f"{where}.{key}.{name}: already declared in {seen[key][name]}"
                    )
                if key == "messages":
                    if not _MESSAGE_ID.match(name):
                        raise CatalogError(
                            f"{where}.messages.{name}: message ids are dotted lowercase"
                        )
                    _check_mapping(f"{where}.messages.{name}", definition)
                else:
                    _check_definition(
                        f"{where}.{key}",
                        name,
                        definition,
                        component=(key == "components"),
                    )
                seen[key][name] = where
                # components and functions carry their name in the array form; a
                # message value stays exactly ``{en, zh}`` (openapi.yaml).
                merged[key][name] = (
                    definition if key == "messages" else {"name": name, **definition}
                )
    for key in ("components", "functions"):
        merged[key] = [merged[key][name] for name in sorted(merged[key])]
    merged["messages"] = {
        name: merged["messages"][name] for name in sorted(merged["messages"])
    }
    return merged


def canonical_form(merged: dict) -> bytes:
    """The bytes the catalog hash is taken over: the canonical JSON of the
    merged result (sorted keys, no whitespace, UTF-8 — WP02's one rule)."""
    return canonical_json(merged)


def catalog_sha256(merged: dict) -> str:
    """SHA-256 of :func:`canonical_form`; 64 lowercase hex characters."""
    return sha256_hex(canonical_form(merged))


# ------------------------------------------------------------------ message builders
def _message(operation: str, body: dict) -> dict:
    return {"version": PROTOCOL_VERSION, operation: body}


def binding(path: str) -> dict:
    """``{"@path": path}`` — the only binding spelling (contracts/a2ui-catalog.md)."""
    if not path.startswith("/"):
        raise ValueError(f"bindings are absolute paths, got {path!r}")
    return {"@path": path}


def create_surface(surface_id: str, *, catalog_id: str = BASIC_CATALOG_ID) -> dict:
    """``createSurface``: a rendering area the agent populates."""
    if not surface_id:
        raise ValueError("surface_id must not be empty")
    return _message("createSurface", {"surfaceId": surface_id, "catalogId": catalog_id})


def component(component_id: str, component_type: str, **properties: Any) -> dict:
    """One component entry of ``updateComponents`` (``id`` + ``component`` + props)."""
    if not component_id or not component_type:
        raise ValueError("a component needs an id and a component type")
    return {"id": component_id, "component": component_type, **properties}


def update_components(surface_id: str, components: list[dict]) -> dict:
    """``updateComponents``: the component tree (full or partial update)."""
    if not surface_id or not components:
        raise ValueError("updateComponents needs a surface and at least one component")
    return _message(
        "updateComponents", {"surfaceId": surface_id, "components": list(components)}
    )


def update_data_model(surface_id: str, path: str, value: Any) -> dict:
    """``updateDataModel``: data written by the server, read through ``@path``."""
    if not path.startswith("/"):
        raise ValueError(f"data model paths are absolute, got {path!r}")
    return _message(
        "updateDataModel", {"surfaceId": surface_id, "path": path, "value": value}
    )


def handwritten_card_messages(surface_id: str = "dev-card") -> list[dict]:
    """The ``#dev`` page's handwritten card: protocol messages written by code.

    Not a domain artifact card and not in the catalog — built from the Basic
    Catalog's ``Card``, ``Column``, ``Text`` and ``Divider``. Every number in
    it is sample data and says so (C-003).

    """
    return [
        create_surface(surface_id),
        update_components(
            surface_id,
            [
                component("root", "Column", children=["card"]),
                component("card", "Card", child="inner"),
                component(
                    "inner",
                    "Column",
                    children=["title", "rule", "body", "note"],
                ),
                component("title", "Text", text=binding("/title")),
                component("rule", "Divider", axis="horizontal"),
                component("body", "Text", text=binding("/body")),
                component("note", "Text", text=binding("/note"), variant="caption"),
            ],
        ),
        update_data_model(
            surface_id,
            "/",
            {
                "title": "示例数据 · 手写卡片",
                "body": "这是一张由代码直接书写的协议消息渲染出的卡片，不是领域产物卡片。",
                "note": "示例数据 · 3 个类、0 个真实来源",
            },
        ),
    ]


__all__ = [
    "BASIC_CATALOG_ID",
    "CATALOG_ID",
    "CATALOG_RELPATH",
    "CARDS_RELPATH",
    "PROTOCOL_VERSION",
    "CatalogError",
    "MAX_SAFE_INTEGER",
    "binding",
    "canonical_form",
    "catalog_sha256",
    "component",
    "create_surface",
    "handwritten_card_messages",
    "merge_documents",
    "update_components",
    "update_data_model",
]
