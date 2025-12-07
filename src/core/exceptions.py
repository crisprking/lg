"""
Custom exceptions for the Atelier Intelligence platform.

Provides structured error handling with proper HTTP status codes
and detailed error messages for luxury fashion operations.
"""

from typing import Any


class AtelierException(Exception):
    """Base exception for all platform errors."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"
    message: str = "An unexpected error occurred"

    def __init__(
        self,
        message: str | None = None,
        details: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        self.message = message or self.message
        self.details = details or {}
        if error_code:
            self.error_code = error_code
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        """Convert exception to dictionary for API response."""
        return {
            "error": True,
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }


class AuthenticationError(AtelierException):
    """Raised when authentication fails."""

    status_code = 401
    error_code = "AUTHENTICATION_ERROR"
    message = "Authentication required"


class AuthorizationError(AtelierException):
    """Raised when user lacks required permissions."""

    status_code = 403
    error_code = "AUTHORIZATION_ERROR"
    message = "You do not have permission to perform this action"


class ValidationError(AtelierException):
    """Raised when input validation fails."""

    status_code = 422
    error_code = "VALIDATION_ERROR"
    message = "Invalid input provided"


class NotFoundError(AtelierException):
    """Raised when requested resource is not found."""

    status_code = 404
    error_code = "NOT_FOUND"
    message = "The requested resource was not found"


class ConflictError(AtelierException):
    """Raised when there's a conflict with existing resource."""

    status_code = 409
    error_code = "CONFLICT"
    message = "Resource already exists or conflicts with current state"


class RateLimitError(AtelierException):
    """Raised when rate limit is exceeded."""

    status_code = 429
    error_code = "RATE_LIMIT_EXCEEDED"
    message = "Too many requests, please try again later"


class BlockchainError(AtelierException):
    """Raised when blockchain operations fail."""

    status_code = 502
    error_code = "BLOCKCHAIN_ERROR"
    message = "Blockchain operation failed"


class PaymentError(AtelierException):
    """Raised when payment processing fails."""

    status_code = 402
    error_code = "PAYMENT_ERROR"
    message = "Payment processing failed"


class AIServiceError(AtelierException):
    """Raised when AI service operations fail."""

    status_code = 503
    error_code = "AI_SERVICE_ERROR"
    message = "AI service temporarily unavailable"


class StorageError(AtelierException):
    """Raised when storage operations fail."""

    status_code = 503
    error_code = "STORAGE_ERROR"
    message = "Storage service temporarily unavailable"


# Luxury-specific exceptions

class AuthenticityVerificationError(AtelierException):
    """Raised when product authenticity cannot be verified."""

    status_code = 422
    error_code = "AUTHENTICITY_VERIFICATION_FAILED"
    message = "Product authenticity could not be verified"


class ExclusiveAccessError(AtelierException):
    """Raised when user doesn't have exclusive access to a product or sale."""

    status_code = 403
    error_code = "EXCLUSIVE_ACCESS_REQUIRED"
    message = "This item requires exclusive access privileges"


class WaitlistError(AtelierException):
    """Raised when waitlist operations fail."""

    status_code = 400
    error_code = "WAITLIST_ERROR"
    message = "Waitlist operation failed"


class InventoryError(AtelierException):
    """Raised when inventory constraints are violated."""

    status_code = 409
    error_code = "INVENTORY_ERROR"
    message = "Item is no longer available"


class CraftsmanshipError(AtelierException):
    """Raised when craftsmanship verification fails."""

    status_code = 422
    error_code = "CRAFTSMANSHIP_ERROR"
    message = "Craftsmanship verification failed"
