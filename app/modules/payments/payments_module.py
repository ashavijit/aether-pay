"""Payments module declaration."""

from __future__ import annotations

from aether import Module

from app.modules.accounts.accounts_module import AccountsModule
from app.modules.payments.payments_controller import PaymentsController
from app.modules.payments.payments_service import PaymentsService
from app.modules.payments.reconciliation_service import ReconciliationService


@Module(
    # Importing AccountsModule grants access to its exported AccountsService.
    imports=[AccountsModule],
    controllers=[PaymentsController],
    providers=[PaymentsService, ReconciliationService],
    # Export ReconciliationService so HealthModule can report ledger status.
    exports=[PaymentsService, ReconciliationService],
)
class PaymentsModule:
    """Encapsulate payments, double-entry ledger, and reconciliation."""
