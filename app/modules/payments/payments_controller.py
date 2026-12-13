"""HTTP controller for payment and ledger endpoints."""

from __future__ import annotations

from typing import Annotated

from aether_http import (
    Body,
    Controller,
    Get,
    Header,
    HttpCode,
    Param,
    Post,
    RateLimitConfig,
    RateLimitGuard,
    UseGuards,
)

from app.modules.payments.payments_dto import CreatePaymentRequest
from app.modules.payments.payments_service import PaymentsService


@Controller("/payments", tags=["payments"])
@UseGuards(RateLimitGuard(RateLimitConfig(max_requests=60, window_seconds=60.0)))
class PaymentsController:
    """Execute, query, refund, and audit payments."""

    def __init__(self, payments: PaymentsService) -> None:
        self._payments = payments

    @Post("/")
    @HttpCode(201)
    async def create_payment(
        self,
        body: Annotated[CreatePaymentRequest, Body()],
        idempotency_key: Annotated[str | None, Header("idempotency-key")] = None,
    ) -> dict[str, object]:
        payment = await self._payments.create(body, idempotency_key=idempotency_key)
        return payment.to_dict()

    @Get("/")
    async def list_payments(self) -> dict[str, object]:
        payments = await self._payments.list_all()
        return {
            "payments": [payment.to_dict() for payment in payments],
            "count": len(payments),
        }

    @Get("/{payment_id}")
    async def get_payment(
        self,
        payment_id: Annotated[str, Param()],
    ) -> dict[str, object]:
        payment = await self._payments.get_by_id(payment_id)
        return payment.to_dict()

    @Post("/{payment_id}/refund")
    @HttpCode(200)
    async def refund_payment(
        self,
        payment_id: Annotated[str, Param()],
    ) -> dict[str, object]:
        payment = await self._payments.refund(payment_id)
        return payment.to_dict()

    @Get("/{payment_id}/ledger")
    async def get_ledger(
        self,
        payment_id: Annotated[str, Param()],
    ) -> dict[str, object]:
        entries = await self._payments.get_ledger(payment_id)
        return {
            "payment_id": payment_id,
            "entries": [entry.to_dict() for entry in entries],
        }
