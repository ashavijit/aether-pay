"""Shared domain types, protocols, and constants.

Aether uses Python typing (Protocols, dataclasses, Literals) instead of
runtime magic so IDEs and strict type checkers can verify every dependency.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal, Protocol

Currency = Literal["USD", "EUR", "INR", "GBP"]
PaymentStatus = Literal["succeeded", "refunded"]
LedgerEntryType = Literal["debit", "credit", "debit_refund", "credit_refund"]

ALLOWED_CURRENCIES: frozenset[str] = frozenset({"USD", "EUR", "INR", "GBP"})


class Clock(Protocol):
    """Port/interface for timestamps so tests can inject a fixed clock."""

    def now_iso(self) -> str: ...


class SystemClock:
    """Default production clock returning UTC ISO-8601 timestamps."""

    def now_iso(self) -> str:
        return datetime.now(UTC).isoformat()


@dataclass(frozen=True, slots=True)
class PaymentPolicy:
    """Immutable business rules injected via DI rather than hardcoded."""

    min_amount_cents: int = 1
    max_amount_cents: int = 10_000_000
    account_cache_ttl_seconds: float = 60.0
    idempotency_ttl_seconds: float = 3600.0
