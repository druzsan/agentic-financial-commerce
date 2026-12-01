"""In-memory implementations of the storage ports, for tests and local experiments."""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from gateway.domain.audit import Actor, AuditEvent, next_event
from gateway.domain.cases import Case, CaseStatus
from gateway.domain.orders import Order
from gateway.ports import Clock


@dataclass
class InMemoryCases:
    _cases: dict[str, Case] = field(default_factory=dict)

    async def get(self, case_id: str) -> Case | None:
        return self._cases.get(case_id)

    async def save(self, case: Case) -> None:
        self._cases[case.id] = case

    async def list(self, status: CaseStatus | None = None) -> Sequence[Case]:
        return [case for case in self._cases.values() if status in (None, case.status)]


@dataclass
class InMemoryOrders:
    _orders: dict[str, Order] = field(default_factory=dict)

    async def get(self, order_id: str) -> Order | None:
        return self._orders.get(order_id)

    async def save(self, order: Order) -> None:
        self._orders[order.id] = order

    async def list_for_mandate(self, mandate_id: str) -> Sequence[Order]:
        return [order for order in self._orders.values() if order.mandate_id == mandate_id]

    async def list_for_case(self, case_id: str) -> Sequence[Order]:
        return [order for order in self._orders.values() if order.case_id == case_id]


@dataclass
class InMemoryAuditLog:
    clock: Clock
    _events: dict[str, list[AuditEvent]] = field(default_factory=lambda: defaultdict(list))

    async def append(
        self, subject_id: str, type: str, actor: Actor, data: Mapping[str, Any]
    ) -> AuditEvent:
        chain = self._events[subject_id]
        event = next_event(
            chain[-1] if chain else None,
            subject_id=subject_id,
            type=type,
            actor=actor,
            data=data,
            at=self.clock(),
        )
        chain.append(event)
        return event

    async def events(self, subject_id: str) -> Sequence[AuditEvent]:
        return list(self._events[subject_id])


@dataclass
class InMemoryOneTimeValues:
    _used: dict[str, datetime] = field(default_factory=dict)

    async def use_once(self, value: str, expires_at: datetime) -> bool:
        if value in self._used:
            return False
        self._used[value] = expires_at
        return True
