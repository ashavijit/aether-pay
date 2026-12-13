"""Request and response DTOs for the payments module."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CreatePaymentRequest:
    """Payload to transfer funds between two accounts."""

    from_account_id: str
    to_account_id: str
    amount_cents: int
    description: str = ""


@dataclass(frozen=True, slots=True)
class PaymentResponse:
    """Serialized payment resource."""

    id: str
    from_account_id: str
    to_account_id: str
    amount_cents: int
    currency: str
    status: str
    description: str
    idempotency_key: str | None
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: dict[str, object]) -> PaymentResponse:
        idem = row.get("idempotency_key")
        return cls(
            id=str(row["id"]),
            from_account_id=str(row["from_account_id"]),
            to_account_id=str(row["to_account_id"]),
            amount_cents=int(str(row["amount_cents"])),
            currency=str(row["currency"]),
            status=str(row["status"]),
            description=str(row["description"]),
            idempotency_key=str(idem) if idem is not None else None,
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "from_account_id": self.from_account_id,
            "to_account_id": self.to_account_id,
            "amount_cents": self.amount_cents,
            "currency": self.currency,
            "status": self.status,
            "description": self.description,
            "idempotency_key": self.idempotency_key,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass(frozen=True, slots=True)
class LedgerEntryResponse:
    """Serialized double-entry ledger row."""

    id: str
    payment_id: str
    account_id: str
    entry_type: str
    amount_cents: int
    created_at: str

    @classmethod
    def from_row(cls, row: dict[str, object]) -> LedgerEntryResponse:
        return cls(
            id=str(row["id"]),
            payment_id=str(row["payment_id"]),
            account_id=str(row["account_id"]),
            entry_type=str(row["entry_type"]),
            amount_cents=int(str(row["amount_cents"])),
            created_at=str(row["created_at"]),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "payment_id": self.payment_id,
            "account_id": self.account_id,
            "entry_type": self.entry_type,
            "amount_cents": self.amount_cents,
            "created_at": self.created_at,
        }
