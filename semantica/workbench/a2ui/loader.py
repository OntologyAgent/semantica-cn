"""Read the catalog files and merge them (the one source of truth).

``catalog.json`` is required; every ``a2ui/cards/*.json`` is optional and is
merged in file-name order (the merged result does not depend on that order).
Adding a card file never needs a code change (FR-079).
"""

from __future__ import annotations

import json
from pathlib import Path

from semantica.workbench.a2ui.core import (
    CARDS_RELPATH,
    CATALOG_RELPATH,
    CatalogError,
    merge_documents,
)


def default_root() -> Path:
    """``semantica/workbench`` — where ``a2ui/catalog.json`` lives."""
    return Path(__file__).resolve().parents[1]


def _read(path: Path) -> dict:
    try:
        document = json.loads(path.read_bytes())
    except (OSError, UnicodeDecodeError) as exc:
        raise CatalogError(
            f"{path.name}: cannot be read ({exc.__class__.__name__})"
        ) from None
    except json.JSONDecodeError as exc:
        raise CatalogError(f"{path.name}: {exc}") from None
    if not isinstance(document, dict):
        raise CatalogError(f"{path.name}: a catalog document is a JSON object")
    return document


def load_catalog(root: Path | None = None) -> dict:
    """The merged catalog: ``catalog.json`` plus ``a2ui/cards/*.json``.

    Args:
        root: The package directory holding ``a2ui/``; the installed package
            by default.

    Returns:
        The canonical merged form (see :func:`merge_documents`).

    Raises:
        CatalogError: When ``catalog.json`` is missing or malformed, or when
            the documents cannot be merged.

    """
    base = Path(root) if root is not None else default_root()
    main = base / CATALOG_RELPATH
    if not main.is_file():
        raise CatalogError(f"{CATALOG_RELPATH}: the catalog file is missing")
    documents: list[tuple[str, dict]] = [("catalog.json", _read(main))]
    cards = base / CARDS_RELPATH
    if cards.is_dir():
        for path in sorted(cards.glob("*.json")):
            documents.append((f"cards/{path.name}", _read(path)))
    return merge_documents(documents)


__all__ = ["default_root", "load_catalog"]
