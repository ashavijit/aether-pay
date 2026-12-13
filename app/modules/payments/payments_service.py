"""Payment execution, idempotency, double-entry ledger, and refund service."""

from __future__ import annotations

import json
import uuid
from typing import Annotated

from aether import Inject, Injectable, OnModuleInit
from aether_database import SqliteDatabase
from aether_events import EventBus
from aether_redis import InMemoryCacheStore

from app.common.errors import (
    InsufficientFundsError,
    InvalidPaymentError,
    PaymentAlreadyRefundedError,
    PaymentNotFoundError,
)
from app.common.tokens import CLOCK_TOKEN, PAYMENT_POLICY_TOKEN
from app.common.types import Clock, LedgerEntryType, PaymentPolicy
from app.modules.accounts.accounts_service import AccountsService
from app.modules.payments.payments_dto import (
    CreatePaymentRequest,
    LedgerEntryResponse,
    PaymentResponse,
)


@Injectable()
class PaymentsService(OnModuleInit):
    """Coordinate account debits/credits, ledger entries, idempotency, and events."""

    def __init__(
        self,
        db: SqliteDatabase,
        cache: InMemoryCacheStore,
        events: EventBus,
        accounts: AccountsService,
        clock: Annotated[Clock, Inject(CLOCK_TOKEN)],
        policy: Annotated[PaymentPolicy, Inject(PAYMENT_POLICY_TOKEN)],
    ) -> None:
        self._db = db
        self._cache = cache
        self._events = events
        self._accounts = accounts
        self._clock = clock
        self._policy = policy

    async def on_module_init(self) -> None:
        """Ensure payments and ledger_entries tables exist."""
        await self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS payments (
                id TEXT PRIMARY KEY,
                from_account_id TEXT NOT NULL,
                to_account_id TEXT NOT NULL,
                amount_cents INTEGER NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL,
                description TEXT NOT NULL,
                idempotency_key TEXT UNIQUE,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        await self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS ledger_entries (
                id TEXT PRIMARY KEY,
                payment_id TEXT NOT NULL,
                account_id TEXT NOT NULL,
                entry_type TEXT NOT NULL,
                amount_cents INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

    async def create(
        self,
        dto: CreatePaymentRequest,
        *,
        idempotency_key: str | None = None,
    ) -> PaymentResponse:
        """Execute a payment transfer with optional idempotency replay."""
        self._validate_request(dto)

        if idempotency_key:
            replay = await self._lookup_idempotent(idempotency_key)
            if replay is not None:
                return replay

        sender = await self._accounts.get_by_id(dto.from_account_id)
        receiver = await self._accounts.get_by_id(dto.to_account_id)

        if sender.currency != receiver.currency:
            raise InvalidPaymentError(
                f"Currency mismatch: {sender.currency} -> {receiver.currency}."
            )
        if sender.balance_cents < dto.amount_cents:
            raise InsufficientFundsError("Insufficient balance in source account.")

        now = self._clock.now_iso()
        payment = PaymentResponse(
            id=f"pay_{uuid.uuid4().hex[:12]}",
            from_account_id=sender.id,
            to_account_id=receiver.id,
            amount_cents=dto.amount_cents,
            currency=sender.currency,
            status="succeeded",
            description=dto.description.strip(),
            idempotency_key=idempotency_key,
            created_at=now,
            updated_at=now,
        )

        await self._accounts.update_balance(
            sender.id, sender.balance_cents - dto.amount_cents
        )
        await self._accounts.update_balance(
            receiver.id, receiver.balance_cents + dto.amount_cents
        )
        await self._db.execute(
            """
            INSERT INTO payments (
                id, from_account_id, to_account_id, amount_cents, currency,
                status, description, idempotency_key, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payment.id,
                payment.from_account_id,
                payment.to_account_id,
                payment.amount_cents,
                payment.currency,
                payment.status,
                payment.description,
                payment.idempotency_key,
                payment.created_at,
                payment.updated_at,
            ),
        )
        await self._record_ledger_pair(
            payment_id=payment.id,
            debit_account_id=sender.id,
            credit_account_id=receiver.id,
            amount_cents=dto.amount_cents,
            debit_type="debit",
            credit_type="credit",
            timestamp=now,
        )

        if idempotency_key:
            await self._cache.set(
                self._idem_key(idempotency_key),
                json.dumps(payment.to_dict()),
                ttl_seconds=self._policy.idempotency_ttl_seconds,
            )

        await self._events.publish("payment.created", payment.to_dict())
        return payment

    async def list_all(self) -> list[PaymentResponse]:
        """Return all payments ordered by newest first."""
        rows = await self._db.fetch_all(
            "SELECT * FROM payments ORDER BY created_at DESC"
        )
        return [PaymentResponse.from_row(row) for row in rows]

    async def get_by_id(self, payment_id: str) -> PaymentResponse:
        """Fetch a single payment by ID."""
        row = await self._db.fetch_one(
            "SELECT * FROM payments WHERE id = ?",
            (payment_id,),
        )
        if row is None:
            raise PaymentNotFoundError(f"Payment '{payment_id}' not found.")
        return PaymentResponse.from_row(row)

    async def get_ledger(self, payment_id: str) -> list[LedgerEntryResponse]:
        """Fetch double-entry ledger rows for a payment."""
        await self.get_by_id(payment_id)
        rows = await self._db.fetch_all(
            "SELECT id, payment_id, account_id, entry_type, amount_cents, created_at "
            "FROM ledger_entries WHERE payment_id = ? ORDER BY created_at ASC",
            (payment_id,),
        )
        return [LedgerEntryResponse.from_row(row) for row in rows]

    async def refund(self, payment_id: str) -> PaymentResponse:
        """Reverse a succeeded payment and append refund ledger entries."""
        payment = await self.get_by_id(payment_id)
        if payment.status == "refunded":
            raise PaymentAlreadyRefundedError(
                f"Payment '{payment_id}' is already refunded."
            )

        sender = await self._accounts.get_by_id(payment.from_account_id)
        receiver = await self._accounts.get_by_id(payment.to_account_id)
        if receiver.balance_cents < payment.amount_cents:
            raise InsufficientFundsError("Destination account lacks funds for refund.")

        now = self._clock.now_iso()
        await self._accounts.update_balance(
            sender.id, sender.balance_cents + payment.amount_cents
        )
        await self._accounts.update_balance(
            receiver.id, receiver.balance_cents - payment.amount_cents
        )
        await self._db.execute(
            "UPDATE payments SET status = ?, updated_at = ? WHERE id = ?",
            ("refunded", now, payment.id),
        )
        await self._record_ledger_pair(
            payment_id=payment.id,
            debit_account_id=receiver.id,
            credit_account_id=sender.id,
            amount_cents=payment.amount_cents,
            debit_type="debit_refund",
            credit_type="credit_refund",
            timestamp=now,
        )

        refunded = PaymentResponse(
            id=payment.id,
            from_account_id=payment.from_account_id,
            to_account_id=payment.to_account_id,
            amount_cents=payment.amount_cents,
            currency=payment.currency,
            status="refunded",
            description=payment.description,
            idempotency_key=payment.idempotency_key,
            created_at=payment.created_at,
            updated_at=now,
        )
        await self._events.publish("payment.refunded", refunded.to_dict())
        return refunded

    def _validate_request(self, dto: CreatePaymentRequest) -> None:
        if dto.from_account_id == dto.to_account_id:
            raise InvalidPaymentError("Source and destination accounts must differ.")
        if dto.amount_cents < self._policy.min_amount_cents:
            raise InvalidPaymentError(
                f"amount_cents must be >= {self._policy.min_amount_cents}."
            )
        if dto.amount_cents > self._policy.max_amount_cents:
            raise InvalidPaymentError(
                f"amount_cents exceeds max limit ({self._policy.max_amount_cents})."
            )

    async def _lookup_idempotent(self, idempotency_key: str) -> PaymentResponse | None:
        cached = await self._cache.get(self._idem_key(idempotency_key))
        if cached is not None:
            row: dict[str, object] = json.loads(cached)
            return PaymentResponse.from_row(row)

        existing = await self._db.fetch_one(
            "SELECT * FROM payments WHERE idempotency_key = ?",
            (idempotency_key,),
        )
        if existing is None:
            return None

        payment = PaymentResponse.from_row(existing)
        await self._cache.set(
            self._idem_key(idempotency_key),
            json.dumps(payment.to_dict()),
            ttl_seconds=self._policy.idempotency_ttl_seconds,
        )
        return payment

    async def _record_ledger_pair(
        self,
        *,
        payment_id: str,
        debit_account_id: str,
        credit_account_id: str,
        amount_cents: int,
        debit_type: LedgerEntryType,
        credit_type: LedgerEntryType,
        timestamp: str,
    ) -> None:
        sql = """
            INSERT INTO ledger_entries
                (id, payment_id, account_id, entry_type, amount_cents, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        await self._db.execute(
            sql,
            (
                f"led_{uuid.uuid4().hex[:12]}",
                payment_id,
                debit_account_id,
                debit_type,
                amount_cents,
                timestamp,
            ),
        )
        await self._db.execute(
            sql,
            (
                f"led_{uuid.uuid4().hex[:12]}",
                payment_id,
                credit_account_id,
                credit_type,
                amount_cents,
                timestamp,
            ),
        )

    @staticmethod
    def _idem_key(idempotency_key: str) -> str:
        return f"idem:{idempotency_key}"
