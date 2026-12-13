"""Root application module composing infrastructure and feature modules.

Think of ``AppModule`` as the wiring diagram of your backend:
- Infrastructure modules (DB, cache, events, scheduler) are imported once here.
- Feature modules (accounts, payments, audit, health) stay self-contained and
  communicate only through explicitly exported services.
"""

from __future__ import annotations

from aether import Module
from aether_database import DatabaseModule
from aether_events import EventsModule
from aether_jobs import ScheduleModule
from aether_redis import RedisModule

from app.common.shared_module import SharedModule
from app.modules.accounts.accounts_module import AccountsModule
from app.modules.audit.audit_module import AuditModule
from app.modules.health.health_module import HealthModule
from app.modules.payments.payments_module import PaymentsModule


def create_app_module(*, dsn: str = "aether_pay.db") -> type[object]:
    """Build the root ``AppModule`` configured with the given SQLite DSN.

    A factory function lets production use a real SQLite file while tests pass
    ``dsn=":memory:"`` for fast, isolated runs.
    """

    @Module(
        imports=[
            # global_module=True shares the DB and cache adapters across all modules.
            SharedModule,
            DatabaseModule.for_root(dsn=dsn, global_module=True),
            RedisModule.for_root(global_module=True),
            EventsModule,
            ScheduleModule,
            # Feature modules: each owns its own DTOs, service, and controller.
            AccountsModule,
            PaymentsModule,
            AuditModule,
            HealthModule,
        ],
    )
    class AppModule:
        """Aether Pay root application module."""

    return AppModule
