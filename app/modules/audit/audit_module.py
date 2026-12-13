"""Audit module declaration."""

from __future__ import annotations

from aether import Module

from app.modules.audit.audit_controller import AuditController
from app.modules.audit.audit_service import AuditService


@Module(
    controllers=[AuditController],
    providers=[AuditService],
    exports=[AuditService],
)
class AuditModule:
    """Encapsulate event-driven audit logging."""
