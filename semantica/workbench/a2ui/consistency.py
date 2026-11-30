"""The catalog contract, checked (FR-073, NFR-005, SC-010) — not vacuously.

``check_catalog`` answers one question for every entry of the merged catalog:
does the renderer implement it? The renderer's registry
(``workbench/src/features/a2ui/registry.json``) is the machine-readable list
of what it implements; this module never starts Node. The golden samples
below are run through the application's own message processor by
``npm run test:a2ui``.

The Basic Catalog's component names come from the registry as well: the
frontend test asserts that list against the installed ``@a2ui/web_core``
package, so a package upgrade that changes it fails there first.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from semantica.workbench.a2ui.core import (
    CATALOG_ID,
    MAX_SAFE_INTEGER,
    PROTOCOL_VERSION,
    binding,
    catalog_sha256,
    component,
    create_surface,
    handwritten_card_messages,
    merge_documents,
    update_components,
    update_data_model,
)

REGISTRY_RELPATH = Path("workbench") / "src" / "features" / "a2ui" / "registry.json"
#: Message ids must be dotted lowercase (contracts/a2ui-catalog.md: 键名用点分命名空间 a2ui.*).
LANGUAGES = ("en", "zh")
MISSING_IMPL_TYPE = "MissingImplCard"


def default_registry_path() -> Path:
    """The registry inside this repository
    (``<repo>/workbench/src/features/a2ui/registry.json``)."""
    return Path(__file__).resolve().parents[3] / REGISTRY_RELPATH


def load_registry(path: Path | None = None) -> dict[str, list[str]]:
    """``{"basic": [...], "components": [...], "functions": [...]}`` as the
    registry declares them."""
    data = json.loads((path or default_registry_path()).read_bytes())
    if not isinstance(data, dict) or set(data) != {"basic", "components", "functions"}:
        raise ValueError(
            "registry.json must have exactly basic, components and functions"
        )
    for key, value in data.items():
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            raise ValueError(f"registry.json: {key} must be a list of names")
        if len(set(value)) != len(value):
            raise ValueError(f"registry.json: {key} lists a name twice")
    return data


def check_catalog(merged: dict, registered: dict[str, Iterable[str]]) -> list[str]:
    """Every problem of the merged catalog against the renderer's registry.

    A catalog entry nobody implements, an implementation of nothing (an
    orphan), a ``allowedParents`` / ``allowedChildren`` reference to a
    component that exists nowhere, a message missing a language — each is one
    string in the result; an empty list means the contract holds.

    Args:
        merged: The canonical merged catalog (:func:`loader.load_catalog`).
        registered: The registry: ``basic`` (Basic Catalog components the
            renderer provides), ``components`` (domain cards it implements),
            ``functions`` (local functions it implements).

    """
    problems: list[str] = []
    basic = set(registered.get("basic", ()))
    domain = set(registered.get("components", ()))
    functions = set(registered.get("functions", ()))
    known = basic | domain

    catalog_components = {entry["name"] for entry in merged.get("components", [])}
    catalog_functions = {entry["name"] for entry in merged.get("functions", [])}
    for name in sorted(catalog_components - domain):
        problems.append(f"component {name} is declared but not implemented")
    for name in sorted(domain - catalog_components):
        problems.append(f"implementation {name} has no catalog component (orphan)")
    for name in sorted(catalog_functions - functions):
        problems.append(f"function {name} is declared but not implemented")
    for name in sorted(functions - catalog_functions):
        problems.append(f"function implementation {name} has no catalog entry (orphan)")

    for entry in merged.get("components", []):
        where = f"component {entry['name']}"
        for key in ("allowedParents", "allowedChildren"):
            for referenced in entry.get(key, []) or []:
                if referenced not in known and referenced != "Surface":
                    problems.append(
                        f"{where}: {key} references {referenced}, which no "
                        "catalog declares"
                    )
        if entry.get("allowedParents") == [] or entry.get("allowedChildren") == []:
            problems.append(
                f"{where}: an empty allowed list allows nothing; omit it instead"
            )

    for name, text in merged.get("messages", {}).items():
        if not name.startswith("a2ui."):
            problems.append(f"message {name}: ids live under the a2ui.* namespace")
        for language in LANGUAGES:
            value = text.get(language)
            if not isinstance(value, str) or not value.strip():
                problems.append(f"message {name}: {language} text is missing or empty")
    return problems


# ------------------------------------------------------------------ a tricky document
#: A catalog document that exercises every place the two canonical-JSON
#: implementations (Python here, the Node build mirror) could disagree:
#: integer-like keys (JavaScript enumerates them numerically first), non-ASCII
#: and case-sensitive key order, the safe-integer boundaries, strings with
#: quotes, backslashes, control characters, emoji and combining marks, empty
#: containers, and every JSON type. Both sides hash it to the same digest
#: (`tricky-document.sha256`); the values neither side can reproduce — floats,
#: integers beyond 2^53-1, lone surrogates — are refused by both (tests).
TRICKY_DOCUMENT: dict = {
    "catalogId": CATALOG_ID,
    "protocolVersion": PROTOCOL_VERSION,
    "components": {
        "Tricky": {
            "type": "object",
            "description": "示例 · keys in every order and values at every boundary",
            "properties": {
                "component": {"const": "Tricky"},
                "10": {"type": "string"},
                "9": {
                    "type": "number",
                    "maximum": MAX_SAFE_INTEGER,
                    "minimum": -MAX_SAFE_INTEGER,
                },
                "1": {"type": "integer", "default": 0},
                "A": {"type": "boolean"},
                "a": {"type": "null"},
                "Z": {"type": "array", "items": {"type": "string"}, "maxItems": 2},
                "z": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
                "名前": {"type": "string", "maxLength": 3},
                "名": {"type": "string"},
                # UTF-16 code-unit order puts the astral key (a surrogate pair,
                # 0xD800…) BEFORE U+E000; code-point order puts it after.
                "\ue000": {"type": "string"},
                "𐀀": {"type": "string"},
                "emoji": {"type": "string", "description": "é 👨‍👩‍👧‍👦 عربى RTL"},
                "quoted": {
                    "type": "string",
                    "description": (
                        'line1\nline2\ttab "quoted" back\\slash \u0001 control'
                    ),
                },
            },
            "required": ["component"],
            "allowedParents": ["Column", "a", "A", "名"],
            "allowedChildren": [],
        }
    },
    "functions": {
        "trickyFn": {
            "type": "object",
            "returnType": "string",
            "properties": {
                "@call": {"const": "trickyFn"},
                "args": {
                    "type": "object",
                    "properties": {"2": {"type": "string"}, "1": {"type": "integer"}},
                    "required": ["1"],
                    "unevaluatedProperties": False,
                },
            },
            "required": ["@call", "args"],
        }
    },
    "messages": {
        "a2ui.tricky.quoted": {"en": 'Say "hi"\n', "zh": "说「你好」\n"},
        "a2ui.tricky.empty": {"en": "0 bytes", "zh": "0 字节"},
    },
}


# ------------------------------------------------------------------ golden samples
def _dump(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )


def missing_impl_messages(surface_id: str = "missing-impl") -> list[dict]:
    """A batch that declares a component no renderer implements — on purpose."""
    return [
        create_surface(surface_id),
        update_components(
            surface_id,
            [
                component("root", "Column", children=["title", "ghost"]),
                component("title", "Text", text=binding("/title")),
                component("ghost", MISSING_IMPL_TYPE, title=binding("/title")),
            ],
        ),
        update_data_model(surface_id, "/", {"title": "示例数据 · 缺实现样本"}),
    ]


def reconnect_messages(surface_id: str = "reconnect") -> dict[str, list[dict]]:
    """The first batch of a surface, then the batch a reconnecting client
    re-delivers: data updates only (R-17: repeating them is silent)."""
    first = handwritten_card_messages(surface_id)
    again = [update_data_model(surface_id, "/title", "示例数据 · 续接后的标题")]
    return {"first": first, "reconnect": again}


def duplicate_create_messages(surface_id: str = "duplicate") -> list[dict]:
    """Creating the same surface twice: the second is an integrity error (X-17)."""
    return [create_surface(surface_id), create_surface(surface_id)]


def export_golden(out_dir: Path, merged: dict | None = None) -> dict[str, Path]:
    """Write the golden samples under ``out_dir``; returns the files written.

    Args:
        out_dir: ``tests/workbench/a2ui/golden/base`` in the repository.
        merged: The merged catalog; loaded from the package when ``None``.

    """
    from semantica.workbench.a2ui.loader import load_catalog

    if merged is None:
        merged = load_catalog()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "catalog": out_dir / "catalog.json",
        "sha256": out_dir / "catalog.sha256",
        "handwritten-card": out_dir / "handwritten-card.json",
        "reconnect": out_dir / "reconnect.json",
        "duplicate-create": out_dir / "duplicate-create.json",
        "missing-impl": out_dir / "missing-impl.json",
        "tricky": out_dir / "tricky-document.json",
        "tricky-sha256": out_dir / "tricky-document.sha256",
    }
    _dump(files["catalog"], merged)
    files["sha256"].write_text(catalog_sha256(merged) + "\n", encoding="utf-8")
    _dump(
        files["handwritten-card"],
        {
            "description": (
                "The #dev page's handwritten card (sample data, written by code)."
            ),
            "surfaceId": "dev-card",
            "messages": handwritten_card_messages(),
        },
    )
    _dump(
        files["reconnect"],
        {
            "description": (
                "First batch, then the data-only batch a reconnect re-delivers."
            ),
            **reconnect_messages(),
        },
    )
    _dump(
        files["duplicate-create"],
        {
            "description": "The same surface created twice.",
            "messages": duplicate_create_messages(),
        },
    )
    _dump(
        files["missing-impl"],
        {
            "description": (
                "Declares a component no renderer implements; must be intercepted."
            ),
            "surfaceId": "missing-impl",
            "unknownType": MISSING_IMPL_TYPE,
            "messages": missing_impl_messages(),
        },
    )
    _dump(files["tricky"], TRICKY_DOCUMENT)
    files["tricky-sha256"].write_text(tricky_document_sha256() + "\n", encoding="utf-8")
    return files


def tricky_document_sha256() -> str:
    """The catalog hash of the tricky document alone (both sides must agree)."""
    return catalog_sha256(merge_documents([("tricky-document.json", TRICKY_DOCUMENT)]))


__all__ = [
    "LANGUAGES",
    "MISSING_IMPL_TYPE",
    "REGISTRY_RELPATH",
    "TRICKY_DOCUMENT",
    "check_catalog",
    "tricky_document_sha256",
    "default_registry_path",
    "duplicate_create_messages",
    "export_golden",
    "load_registry",
    "missing_impl_messages",
    "reconnect_messages",
]
