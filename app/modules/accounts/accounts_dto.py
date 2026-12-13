"""Request and response DTOs for the accounts module."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CreateAccountRequest:
    """Payload to open a new customer or merchant account."""

    owner: str
    currency: str = "USD"
    initial_balance_cents: int = 0


@dataclass(frozen=True, slots=True)
class AccountResponse:
    """Serialized account resource returned by the API."""

    id: str
    owner: str
    currency: str
    balance_cents: int
    created_at: str

    @classmethod
    def from_row(cls, row: dict[str, object]) -> AccountResponse:
        return cls(
            id=str(row["id"]),
            owner=str(row["owner"]),
            currency=str(row["currency"]),
            balance_cents=int(str(row["balance_cents"])),
            created_at=str(row["created_at"]),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "owner": self.owner,
            "currency": self.currency,
            "balance_cents": self.balance_cents,
            "created_at": self.created_at,
        }
