"""HTTP controller for account endpoints."""

from __future__ import annotations

from typing import Annotated

from aether_http import Body, Controller, Get, HttpCode, Param, Post

from app.modules.accounts.accounts_dto import CreateAccountRequest
from app.modules.accounts.accounts_service import AccountsService


@Controller("/accounts", tags=["accounts"])
class AccountsController:
    """Create and inspect customer and merchant accounts."""

    def __init__(self, accounts: AccountsService) -> None:
        self._accounts = accounts

    @Post("/")
    @HttpCode(201)
    async def create_account(
        self,
        body: Annotated[CreateAccountRequest, Body()],
    ) -> dict[str, object]:
        account = await self._accounts.create(body)
        return account.to_dict()

    @Get("/")
    async def list_accounts(self) -> dict[str, object]:
        accounts = await self._accounts.list_all()
        return {
            "accounts": [account.to_dict() for account in accounts],
            "count": len(accounts),
        }

    @Get("/{account_id}")
    async def get_account(
        self,
        account_id: Annotated[str, Param()],
    ) -> dict[str, object]:
        account = await self._accounts.get_by_id(account_id)
        return account.to_dict()
