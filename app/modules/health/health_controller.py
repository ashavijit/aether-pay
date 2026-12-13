"""HTTP controller for liveness and reconciliation health checks."""

from __future__ import annotations

from aether_http import Controller, Get

from app.modules.payments.reconciliation_service import ReconciliationService


@Controller("/health", tags=["health"])
class HealthController:
    """Report application status and latest ledger parity result."""

    def __init__(self, reconciliation: ReconciliationService) -> None:
        self._reconciliation = reconciliation

    @Get("/")
    async def health(self) -> dict[str, object]:
        return {
            "status": "ok" if self._reconciliation.last_balanced else "degraded",
            "ledger_balanced": self._reconciliation.last_balanced,
            "reconciliation_runs": self._reconciliation.runs,
        }
