"""Domain-event audit trail service."""

from __future__ import annotations

from typing import Annotated

from aether import Inject, Injectable, OnModuleInit
from aether_events import EventBus, OnEvent

from app.common.tokens import CLOCK_TOKEN
from app.common.types import Clock


@Injectable()
class AuditService(OnModuleInit):
    """Subscribe to payment events and store a structured audit log."""

    def __init__(
        self,
        events: EventBus,
        clock: Annotated[Clock, Inject(CLOCK_TOKEN)],
    ) -> None:
        self._events = events
        self._clock = clock
        self._records: list[dict[str, object]] = []

    async def on_module_init(self) -> None:
        # Register @OnEvent methods with the shared EventBus during startup.
        self._events.register_handlers(self)

    @OnEvent("payment.created")
    async def on_payment_created(self, payload: object) -> None:
        self._records.append(
            {
                "event": "payment.created",
                "payload": payload,
                "at": self._clock.now_iso(),
            }
        )

    @OnEvent("payment.refunded")
    async def on_payment_refunded(self, payload: object) -> None:
        self._records.append(
            {
                "event": "payment.refunded",
                "payload": payload,
                "at": self._clock.now_iso(),
            }
        )

    def recent(self, limit: int = 50) -> list[dict[str, object]]:
        """Return newest audit records first."""
        return list(reversed(self._records[-limit:]))
