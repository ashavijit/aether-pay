"""End-to-end tests for the modular Aether Pay backend."""

from __future__ import annotations

import unittest

from aether_testing import TestApplication

from app.app_module import create_app_module
from app.common.tokens import CLOCK_TOKEN
from app.modules.payments.reconciliation_service import ReconciliationService


class FixedClock:
    """Deterministic clock for reproducible test assertions."""

    def now_iso(self) -> str:
        return "2026-12-13T18:00:00+00:00"


class PaymentBackendTests(unittest.IsolatedAsyncioTestCase):
    """Exercise accounts, payments, idempotency, refunds, reconciliation, and audit."""

    async def test_full_payment_lifecycle(self) -> None:
        test_app = TestApplication(create_app_module(dsn=":memory:"))
        test_app.override_value(CLOCK_TOKEN, FixedClock())

        async with test_app as app:
            async with app.create_http_client() as client:
                health = await client.get("/health")
                self.assertEqual(health.status_code, 200)
                self.assertEqual(health.json()["status"], "ok")

                alice = (
                    await client.post(
                        "/accounts",
                        json={
                            "owner": "Alice",
                            "currency": "USD",
                            "initial_balance_cents": 10000,
                        },
                    )
                ).json()
                self.assertEqual(alice["created_at"], "2026-12-13T18:00:00+00:00")

                bob = (
                    await client.post(
                        "/accounts",
                        json={
                            "owner": "Bob",
                            "currency": "USD",
                            "initial_balance_cents": 2500,
                        },
                    )
                ).json()

                pay_resp = await client.post(
                    "/payments",
                    headers={"idempotency-key": "idem-order-1"},
                    json={
                        "from_account_id": alice["id"],
                        "to_account_id": bob["id"],
                        "amount_cents": 3000,
                        "description": "Order #1",
                    },
                )
                self.assertEqual(pay_resp.status_code, 201)
                payment = pay_resp.json()
                self.assertEqual(payment["status"], "succeeded")

                # Idempotency replay returns the original payment without double-debit.
                replay_resp = await client.post(
                    "/payments",
                    headers={"idempotency-key": "idem-order-1"},
                    json={
                        "from_account_id": alice["id"],
                        "to_account_id": bob["id"],
                        "amount_cents": 3000,
                        "description": "Order #1",
                    },
                )
                self.assertEqual(replay_resp.status_code, 201)
                self.assertEqual(replay_resp.json()["id"], payment["id"])

                alice_after = (await client.get(f"/accounts/{alice['id']}")).json()
                bob_after = (await client.get(f"/accounts/{bob['id']}")).json()
                self.assertEqual(alice_after["balance_cents"], 7000)
                self.assertEqual(bob_after["balance_cents"], 5500)

                # Overdraft rejected with 409 Conflict.
                overdraft = await client.post(
                    "/payments",
                    json={
                        "from_account_id": alice["id"],
                        "to_account_id": bob["id"],
                        "amount_cents": 999999,
                    },
                )
                self.assertEqual(overdraft.status_code, 409)

                # Double-entry ledger records balanced debit + credit pair.
                entries = (
                    await client.get(f"/payments/{payment['id']}/ledger")
                ).json()["entries"]
                self.assertEqual(len(entries), 2)
                self.assertEqual(
                    {entry["entry_type"] for entry in entries}, {"debit", "credit"}
                )

                # Refund reverses balances and marks payment refunded.
                refund_resp = await client.post(f"/payments/{payment['id']}/refund")
                self.assertEqual(refund_resp.status_code, 200)
                self.assertEqual(refund_resp.json()["status"], "refunded")

                # Second refund is rejected.
                double_refund = await client.post(f"/payments/{payment['id']}/refund")
                self.assertEqual(double_refund.status_code, 409)

                alice_final = (await client.get(f"/accounts/{alice['id']}")).json()
                bob_final = (await client.get(f"/accounts/{bob['id']}")).json()
                self.assertEqual(alice_final["balance_cents"], 10000)
                self.assertEqual(bob_final["balance_cents"], 2500)

                # Reconciliation job reports balanced ledger.
                reconciliation = await app.resolve(ReconciliationService)
                self.assertTrue(await reconciliation.reconcile())
                self.assertEqual(reconciliation.runs, 1)

                # Domain audit events were captured by @OnEvent handlers.
                audit = (await client.get("/audit")).json()
                event_names = [item["event"] for item in audit["events"]]
                self.assertIn("payment.created", event_names)
                self.assertIn("payment.refunded", event_names)


if __name__ == "__main__":
    unittest.main()
