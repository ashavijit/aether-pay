"""Domain exceptions mapped to HTTP error responses."""

from __future__ import annotations

from aether_http import BadRequestException, ConflictException, NotFoundException


class InvalidCurrencyError(BadRequestException):
    """Raised when an unsupported currency code is supplied."""


class InvalidAccountError(BadRequestException):
    """Raised when account creation input fails domain validation."""


class InvalidPaymentError(BadRequestException):
    """Raised when payment input fails domain validation."""


class AccountNotFoundError(NotFoundException):
    """Raised when an account ID does not exist."""


class PaymentNotFoundError(NotFoundException):
    """Raised when a payment ID does not exist."""


class InsufficientFundsError(ConflictException):
    """Raised when an account lacks funds for a debit or refund."""


class PaymentAlreadyRefundedError(ConflictException):
    """Raised when attempting to refund an already-refunded payment."""
