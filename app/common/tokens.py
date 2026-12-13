"""Typed dependency injection tokens.

When you depend on an interface (Protocol) or a config dataclass rather than
a concrete class, bind a ``Token[T]``. Any module can then inject it with:

    clock: Annotated[Clock, Inject(CLOCK_TOKEN)]
"""

from __future__ import annotations

from aether import Token

from app.common.types import Clock, PaymentPolicy

CLOCK_TOKEN: Token[Clock] = Token("aether_pay.clock")
PAYMENT_POLICY_TOKEN: Token[PaymentPolicy] = Token("aether_pay.payment_policy")
