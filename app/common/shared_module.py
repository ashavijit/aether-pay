"""Global shared module exporting typed DI tokens.

Marking a module ``@Global()`` makes its exported providers visible to every
feature module without repeating ``imports=[SharedModule]`` everywhere.
"""

from __future__ import annotations

from aether import Global, Module, Provider

from app.common.tokens import CLOCK_TOKEN, PAYMENT_POLICY_TOKEN
from app.common.types import PaymentPolicy, SystemClock


@Global()
@Module(
    providers=[
        # Provider(provide=..., use_value=...) binds a pre-built instance to a Token.
        Provider(provide=CLOCK_TOKEN, use_value=SystemClock()),
        Provider(provide=PAYMENT_POLICY_TOKEN, use_value=PaymentPolicy()),
    ],
    exports=[CLOCK_TOKEN, PAYMENT_POLICY_TOKEN],
)
class SharedModule:
    """Expose cross-cutting dependencies to all feature modules."""
