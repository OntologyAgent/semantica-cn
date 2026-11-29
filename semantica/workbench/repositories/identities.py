"""Identities (data-model Entity 18): only the salted hash of an API key is stored."""

from __future__ import annotations

from dataclasses import dataclass

from semantica.workbench.repositories.base import Repository
from semantica.workbench.repositories.projects import json_dumps


@dataclass(frozen=True)
class Identity:
    id: str
    display_name: str
    api_key_hash: str
    roles: list[str]
    is_preset: bool


_COLUMNS = "id, display_name, api_key_hash, roles, is_preset"


class IdentityRepository(Repository):
    def insert(self, identity: Identity) -> Identity:
        """Store an identity. ``api_key_hash`` must already be a salted hash."""
        self._require_tx("identities.insert")
        if not identity.api_key_hash or len(identity.api_key_hash) < 32:
            # A raw key is short; a real salted hash never is. Nothing else can
            # be checked here, so this only catches the most obvious mistake.
            raise ValueError("identities store a salted key hash, never a raw key")
        self._conn.execute(
            f"INSERT INTO identities ({_COLUMNS}) VALUES (?, ?, ?, ?, ?)",
            (
                identity.id,
                identity.display_name,
                identity.api_key_hash,
                json_dumps(sorted(set(identity.roles))),
                int(identity.is_preset),
            ),
        )
        return identity

    def get(self, identity_id: str) -> Identity | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM identities WHERE id = ?", (identity_id,)
        ).fetchone()
        return self._to_dataclass(
            Identity, row, json_fields=("roles",), bool_fields=("is_preset",)
        )

    def find_by_key_hash(self, api_key_hash: str) -> Identity | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM identities WHERE api_key_hash = ?", (api_key_hash,)
        ).fetchone()
        return self._to_dataclass(
            Identity, row, json_fields=("roles",), bool_fields=("is_preset",)
        )

    def list(self) -> list[Identity]:
        rows = self._conn.execute(
            f"SELECT {_COLUMNS} FROM identities ORDER BY display_name, id"
        ).fetchall()
        return self._many(
            Identity, rows, json_fields=("roles",), bool_fields=("is_preset",)
        )

    def count(self) -> int:
        return int(self._conn.execute("SELECT COUNT(*) FROM identities").fetchone()[0])
