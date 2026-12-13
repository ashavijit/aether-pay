"""Periodic background job verifying double-entry ledger balance parity."""

from __future__ import annotations

from aether import Injectable
from aether_database import SqliteDatabase
from aether_jobs import Interval


@Injectable()
class ReconciliationService:
    """Compare total debits against total credits on a recurring interval."""

    def __init__(self, db: SqliteDatabase) -> None:
        self._db = db
        self.runs: int = 0
        self.last_balanced: bool = True

    @Interval(30.0)
    async def reconcile(self) -> bool:
        """Run one ledger parity check and return whether totals match."""
        debits = await self._db.fetch_one(
            "SELECT COALESCE(SUM(amount_cents), 0) AS total "
            "FROM ledger_entries WHERE entry_type LIKE 'debit%'"
        )
        credits = await self._db.fetch_one(
            "SELECT COALESCE(SUM(amount_cents), 0) AS total "
            "FROM ledger_entries WHERE entry_type LIKE 'credit%'"
        )
        debit_total = int(str(debits["total"])) if debits else 0
        credit_total = int(str(credits["total"])) if credits else 0
        self.runs += 1
        self.last_balanced = debit_total == credit_total
        return self.last_balanced
