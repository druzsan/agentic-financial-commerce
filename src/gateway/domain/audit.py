"""The audit trail: an append-only chain of events per case.

Every event contains the hash of its predecessor. Changing or removing an earlier event breaks
the chain and is detectable. Events record decisions and references, not personal data, so
that the trail can be kept while personal data is deleted.
"""

import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict

GENESIS_HASH = "0" * 64


class Actor(StrEnum):
    AGENT = "agent"
    CUSTOMER = "customer"
    BACK_OFFICE = "back_office"
    SYSTEM = "system"


class AuditEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    subject_id: str
    """The case the event belongs to."""
    sequence: int
    type: str
    actor: Actor
    data: dict[str, Any]
    at: datetime
    previous_hash: str
    hash: str


def _digest(
    subject_id: str,
    sequence: int,
    type: str,
    actor: Actor,
    data: Mapping[str, Any],
    at: datetime,
    previous_hash: str,
) -> str:
    canonical = json.dumps(
        {
            "subject_id": subject_id,
            "sequence": sequence,
            "type": type,
            "actor": actor.value,
            "data": data,
            "at": at.isoformat(),
            "previous_hash": previous_hash,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def next_event(
    previous: AuditEvent | None,
    *,
    subject_id: str,
    type: str,
    actor: Actor,
    data: Mapping[str, Any],
    at: datetime,
) -> AuditEvent:
    """Build the event that follows ``previous`` in the chain of a case."""
    sequence = previous.sequence + 1 if previous else 1
    previous_hash = previous.hash if previous else GENESIS_HASH
    return AuditEvent(
        subject_id=subject_id,
        sequence=sequence,
        type=type,
        actor=actor,
        data=dict(data),
        at=at,
        previous_hash=previous_hash,
        hash=_digest(subject_id, sequence, type, actor, data, at, previous_hash),
    )


def chain_is_intact(events: Sequence[AuditEvent]) -> bool:
    expected_previous = GENESIS_HASH
    for position, event in enumerate(events, start=1):
        recomputed = _digest(
            event.subject_id,
            event.sequence,
            event.type,
            event.actor,
            event.data,
            event.at,
            event.previous_hash,
        )
        if (
            event.sequence != position
            or event.previous_hash != expected_previous
            or event.hash != recomputed
        ):
            return False
        expected_previous = event.hash
    return True
