"""Account persistence, balance management, and TTL caching."""

from __future__ import annotations

import json
import uuid
from typing import Annotated

from aether import Inject, Injectable, OnModuleInit
from aether_database import SqliteDatabase
from aether_redis import InMemoryCacheStore

from app.common.errors import (
    AccountNotFoundError,
    InvalidAccountError,
    InvalidCurrencyError,
)
from app.common.tokens import CLOCK_TOKEN, PAYMENT_POLICY_TOKEN
from app.common.types import ALLOWED_CURRENCIES, Clock, PaymentPolicy
from app.modules.accounts.accounts_dto import AccountResponse, CreateAccountRequest


@Injectable()
class AccountsService(OnModuleInit):
    """Manage account records with cache-aside reads."""

    def __init__(
        self,
        db: SqliteDatabase,
        cache: InMemoryCacheStore,
        clock: Annotated[Clock, Inject(CLOCK_TOKEN)],
        policy: Annotated[PaymentPolicy, Inject(PAYMENT_POLICY_TOKEN)],
    ) -> None:
        self._db = db
        self._cache = cache
        self._clock = clock
        self._policy = policy

    async def on_module_init(self) -> None:
        """Ensure the accounts table exists before serving traffic."""
        await self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id TEXT PRIMARY KEY,
                owner TEXT NOT NULL,
                currency TEXT NOT NULL,
                balance_cents INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

    async def create(self, dto: CreateAccountRequest) -> AccountResponse:
        """Validate and persist a new account."""
        owner = dto.owner.strip()
        if not owner:
            raise InvalidAccountError("Account owner is required.")

        currency = dto.currency.upper().strip()
        if currency not in ALLOWED_CURRENCIES:
            raise InvalidCurrencyError(
                f"Unsupported currency '{currency}'. "
                f"Allowed: {sorted(ALLOWED_CURRENCIES)}"
            )

        if dto.initial_balance_cents < 0:
            raise InvalidAccountError("initial_balance_cents cannot be negative.")

        account = AccountResponse(
            id=f"acct_{uuid.uuid4().hex[:12]}",
            owner=owner,
            currency=currency,
            balance_cents=dto.initial_balance_cents,
            created_at=self._clock.now_iso(),
        )
        await self._db.execute(
            """
            INSERT INTO accounts (id, owner, currency, balance_cents, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                account.id,
                account.owner,
                account.currency,
                account.balance_cents,
                account.created_at,
            ),
        )
        await self._cache.set(
            self._cache_key(account.id),
            json.dumps(account.to_dict()),
            ttl_seconds=self._policy.account_cache_ttl_seconds,
        )
        return account

    async def list_all(self) -> list[AccountResponse]:
        """Return all accounts ordered by newest first."""
        rows = await self._db.fetch_all(
            "SELECT id, owner, currency, balance_cents, created_at "
            "FROM accounts ORDER BY created_at DESC"
        )
        return [AccountResponse.from_row(row) for row in rows]

    async def get_by_id(self, account_id: str) -> AccountResponse:
        """Fetch an account by ID using cache-aside lookup."""
        cached = await self._cache.get(self._cache_key(account_id))
        if cached is not None:
            row: dict[str, object] = json.loads(cached)
            return AccountResponse.from_row(row)

        db_row = await self._db.fetch_one(
            "SELECT id, owner, currency, balance_cents, created_at "
            "FROM accounts WHERE id = ?",
            (account_id,),
        )
        if db_row is None:
            raise AccountNotFoundError(f"Account '{account_id}' not found.")

        account = AccountResponse.from_row(db_row)
        await self._cache.set(
            self._cache_key(account_id),
            json.dumps(account.to_dict()),
            ttl_seconds=self._policy.account_cache_ttl_seconds,
        )
        return account

    async def update_balance(self, account_id: str, new_balance_cents: int) -> None:
        """Persist an updated account balance and invalidate its cache entry."""
        await self._db.execute(
            "UPDATE accounts SET balance_cents = ? WHERE id = ?",
            (new_balance_cents, account_id),
        )
        await self._cache.delete(self._cache_key(account_id))

    @staticmethod
    def _cache_key(account_id: str) -> str:
        return f"account:{account_id}"
