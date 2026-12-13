"""Accounts module declaration."""

from __future__ import annotations

from aether import Module

from app.modules.accounts.accounts_controller import AccountsController
from app.modules.accounts.accounts_service import AccountsService


@Module(
    controllers=[AccountsController],
    providers=[AccountsService],
    # Explicitly export AccountsService so other modules (like PaymentsModule)
    # can inject it. Private providers stay hidden by default.
    exports=[AccountsService],
)
class AccountsModule:
    """Encapsulate account CRUD and balance management."""
