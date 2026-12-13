"""Health module declaration."""

from __future__ import annotations

from aether import Module

from app.modules.health.health_controller import HealthController
from app.modules.payments.payments_module import PaymentsModule


@Module(
    imports=[PaymentsModule],
    controllers=[HealthController],
)
class HealthModule:
    """Expose liveness and readiness endpoints."""
