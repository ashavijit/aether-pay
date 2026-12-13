"""HTTP controller for domain audit events."""

from __future__ import annotations

from aether_http import Controller, Get

from app.modules.audit.audit_service import AuditService


@Controller("/audit", tags=["audit"])
class AuditController:
    """Expose recent domain events captured by @OnEvent handlers."""

    def __init__(self, audit: AuditService) -> None:
        self._audit = audit

    @Get("/")
    async def list_events(self) -> dict[str, object]:
        events = self._audit.recent()
        return {"events": events, "count": len(events)}
