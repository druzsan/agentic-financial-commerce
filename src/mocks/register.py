"""Mock of the trust register: who is licensed, under which name, domain and key."""

import json
from dataclasses import dataclass
from pathlib import Path

from fastapi import APIRouter, HTTPException

from artefacts.keys import derive_demo_key, public_key_to_text
from artefacts.provider_profile import LicenceStatus, RegisterEntry


def provider_demo_key_label(provider_id: str) -> str:
    """Label from which a provider's demo key is derived, by the provider and by the register."""
    return f"provider:{provider_id}"


@dataclass(frozen=True)
class Register:
    entries: dict[str, RegisterEntry]

    @classmethod
    def from_file(cls, path: Path) -> "Register":
        """Read the registered providers; the register derives their demo keys itself."""
        entries = {}
        for raw in json.loads(path.read_text()):
            key = derive_demo_key(provider_demo_key_label(raw["provider_id"]))
            entry = RegisterEntry(**raw, public_key=public_key_to_text(key.public_key()))
            entries[entry.provider_id] = entry
        return cls(entries)

    def is_active(self, provider_id: str) -> bool:
        entry = self.entries.get(provider_id)
        return entry is not None and entry.status is LicenceStatus.ACTIVE

    def name_of(self, provider_id: str) -> str:
        entry = self.entries.get(provider_id)
        return entry.name if entry else "Unbekannter Anbieter"


def register_router(register: Register) -> APIRouter:
    router = APIRouter(prefix="/register", tags=["trust register"])

    @router.get("/providers")
    async def list_providers() -> list[RegisterEntry]:
        return list(register.entries.values())

    @router.get("/providers/{provider_id}")
    async def get_provider(provider_id: str) -> RegisterEntry:
        entry = register.entries.get(provider_id)
        if entry is None:
            raise HTTPException(404, "not registered")
        return entry

    return router
