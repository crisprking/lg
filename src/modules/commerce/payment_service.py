"""
Payment processing service for luxury e-commerce.

Handles secure payment processing with Stripe,
including high-value transaction handling.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel

from src.core.config import settings
from src.core.exceptions import PaymentError
from src.core.logging import get_logger

logger = get_logger(__name__)


class PaymentMethod(str, Enum):
    """Supported payment methods."""

    CARD = "card"
    BANK_TRANSFER = "bank_transfer"
    CRYPTO = "crypto"
    APPLE_PAY = "apple_pay"
    GOOGLE_PAY = "google_pay"


class PaymentIntentStatus(str, Enum):
    """Payment intent status."""

    CREATED = "created"
    REQUIRES_PAYMENT = "requires_payment"
    REQUIRES_ACTION = "requires_action"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class PaymentIntent(BaseModel):
    """Payment intent for order processing."""

    id: str
    order_id: str
    client_id: str
    amount: Decimal
    currency: str
    status: PaymentIntentStatus
    payment_method: PaymentMethod | None = None
    client_secret: str | None = None
    stripe_payment_intent_id: str | None = None
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime


class RefundResult(BaseModel):
    """Result of a refund operation."""

    success: bool
    refund_id: str | None = None
    amount: Decimal
    currency: str
    reason: str | None = None
    error: str | None = None


@dataclass
class PaymentDetails:
    """Details of a completed payment."""

    payment_id: str
    amount: Decimal
    currency: str
    payment_method: str
    last_four: str | None = None
    brand: str | None = None
    receipt_url: str | None = None


class PaymentService:
    """
    Service for processing luxury payments.

    Integrates with Stripe for secure payment processing
    with support for high-value transactions.
    """

    def __init__(self) -> None:
        self._stripe = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize Stripe client."""
        try:
            import stripe

            stripe.api_key = settings.stripe_api_key.get_secret_value()
            self._stripe = stripe
            self._initialized = True
            logger.info("payment_service_initialized")

        except ImportError:
            logger.warning("stripe_not_installed")
        except Exception as e:
            logger.error("payment_service_init_failed", error=str(e))

    async def create_payment_intent(
        self,
        order_id: str,
        client_id: str,
        amount: Decimal,
        currency: str = "EUR",
        payment_method_types: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> PaymentIntent:
        """
        Create a payment intent for an order.

        Args:
            order_id: Associated order ID
            client_id: Client making the payment
            amount: Amount to charge (in major currency units)
            currency: Currency code (EUR, USD, etc.)
            payment_method_types: Allowed payment methods
            metadata: Additional metadata

        Returns:
            PaymentIntent with client secret for frontend

        Raises:
            PaymentError: If creation fails
        """
        logger.info(
            "creating_payment_intent",
            order_id=order_id,
            amount=float(amount),
            currency=currency,
        )

        if not self._initialized or not self._stripe:
            # Return mock for development
            return self._create_mock_payment_intent(
                order_id=order_id,
                client_id=client_id,
                amount=amount,
                currency=currency,
            )

        try:
            # Convert to minor currency units (cents/pence)
            amount_minor = int(amount * 100)

            # Default payment methods for luxury
            if not payment_method_types:
                payment_method_types = ["card", "link"]

            # Create Stripe payment intent
            intent = self._stripe.PaymentIntent.create(
                amount=amount_minor,
                currency=currency.lower(),
                payment_method_types=payment_method_types,
                metadata={
                    "order_id": order_id,
                    "client_id": client_id,
                    **(metadata or {}),
                },
                # For high-value transactions, capture manually
                capture_method="manual" if amount >= 10000 else "automatic",
                # Enable 3D Secure for fraud protection
                payment_method_options={
                    "card": {
                        "request_three_d_secure": "automatic",
                    },
                },
            )

            logger.info(
                "payment_intent_created",
                order_id=order_id,
                stripe_id=intent.id,
            )

            return PaymentIntent(
                id=intent.id,
                order_id=order_id,
                client_id=client_id,
                amount=amount,
                currency=currency,
                status=PaymentIntentStatus.REQUIRES_PAYMENT,
                client_secret=intent.client_secret,
                stripe_payment_intent_id=intent.id,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )

        except Exception as e:
            logger.error("payment_intent_creation_failed", error=str(e))
            raise PaymentError(f"Failed to create payment intent: {e}") from e

    async def capture_payment(
        self,
        payment_intent_id: str,
        amount_to_capture: Decimal | None = None,
    ) -> PaymentDetails:
        """
        Capture a previously authorized payment.

        Used for high-value orders where we authorize first,
        then capture after verification/confirmation.

        Args:
            payment_intent_id: Stripe payment intent ID
            amount_to_capture: Amount to capture (for partial capture)

        Returns:
            Payment details

        Raises:
            PaymentError: If capture fails
        """
        if not self._initialized or not self._stripe:
            return self._create_mock_payment_details(payment_intent_id)

        try:
            capture_params = {}
            if amount_to_capture:
                capture_params["amount_to_capture"] = int(amount_to_capture * 100)

            intent = self._stripe.PaymentIntent.capture(
                payment_intent_id,
                **capture_params,
            )

            logger.info(
                "payment_captured",
                payment_intent_id=payment_intent_id,
                amount=intent.amount_received / 100,
            )

            payment_method = intent.payment_method
            card_details = {}
            if payment_method:
                pm = self._stripe.PaymentMethod.retrieve(payment_method)
                if pm.card:
                    card_details = {
                        "last_four": pm.card.last4,
                        "brand": pm.card.brand,
                    }

            return PaymentDetails(
                payment_id=intent.id,
                amount=Decimal(str(intent.amount_received / 100)),
                currency=intent.currency.upper(),
                payment_method=intent.payment_method_types[0] if intent.payment_method_types else "card",
                receipt_url=intent.charges.data[0].receipt_url if intent.charges.data else None,
                **card_details,
            )

        except Exception as e:
            logger.error("payment_capture_failed", error=str(e))
            raise PaymentError(f"Failed to capture payment: {e}") from e

    async def refund_payment(
        self,
        payment_intent_id: str,
        amount: Decimal | None = None,
        reason: str | None = None,
    ) -> RefundResult:
        """
        Refund a payment.

        Args:
            payment_intent_id: Payment intent to refund
            amount: Amount to refund (None for full refund)
            reason: Reason for refund

        Returns:
            RefundResult with status
        """
        logger.info(
            "processing_refund",
            payment_intent_id=payment_intent_id,
            amount=float(amount) if amount else "full",
        )

        if not self._initialized or not self._stripe:
            return RefundResult(
                success=True,
                refund_id=f"re_mock_{payment_intent_id[:8]}",
                amount=amount or Decimal("0"),
                currency="EUR",
                reason=reason,
            )

        try:
            refund_params = {
                "payment_intent": payment_intent_id,
            }
            if amount:
                refund_params["amount"] = int(amount * 100)
            if reason:
                refund_params["reason"] = self._map_refund_reason(reason)

            refund = self._stripe.Refund.create(**refund_params)

            logger.info(
                "refund_processed",
                refund_id=refund.id,
                amount=refund.amount / 100,
            )

            return RefundResult(
                success=True,
                refund_id=refund.id,
                amount=Decimal(str(refund.amount / 100)),
                currency=refund.currency.upper(),
                reason=reason,
            )

        except Exception as e:
            logger.error("refund_failed", error=str(e))
            return RefundResult(
                success=False,
                amount=amount or Decimal("0"),
                currency="EUR",
                error=str(e),
            )

    async def get_payment_status(
        self,
        payment_intent_id: str,
    ) -> PaymentIntentStatus:
        """Get current status of a payment intent."""
        if not self._initialized or not self._stripe:
            return PaymentIntentStatus.SUCCEEDED

        try:
            intent = self._stripe.PaymentIntent.retrieve(payment_intent_id)
            return self._map_stripe_status(intent.status)

        except Exception as e:
            logger.error("status_check_failed", error=str(e))
            raise PaymentError(f"Failed to check payment status: {e}") from e

    async def create_customer(
        self,
        client_id: str,
        email: str,
        name: str,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """
        Create a Stripe customer for a client.

        Returns the Stripe customer ID.
        """
        if not self._initialized or not self._stripe:
            return f"cus_mock_{client_id[:8]}"

        try:
            customer = self._stripe.Customer.create(
                email=email,
                name=name,
                metadata={
                    "client_id": client_id,
                    **(metadata or {}),
                },
            )
            return customer.id

        except Exception as e:
            logger.error("customer_creation_failed", error=str(e))
            raise PaymentError(f"Failed to create customer: {e}") from e

    async def handle_webhook(
        self,
        payload: bytes,
        signature: str,
    ) -> dict[str, Any]:
        """
        Handle Stripe webhook events.

        Args:
            payload: Raw webhook payload
            signature: Stripe signature header

        Returns:
            Processed event data
        """
        if not self._initialized or not self._stripe:
            return {"event_type": "mock", "handled": True}

        try:
            event = self._stripe.Webhook.construct_event(
                payload,
                signature,
                settings.stripe_webhook_secret.get_secret_value(),
            )

            event_type = event.type
            event_data = event.data.object

            logger.info("webhook_received", event_type=event_type)

            # Handle different event types
            if event_type == "payment_intent.succeeded":
                await self._handle_payment_succeeded(event_data)
            elif event_type == "payment_intent.payment_failed":
                await self._handle_payment_failed(event_data)
            elif event_type == "charge.refunded":
                await self._handle_refund(event_data)

            return {
                "event_type": event_type,
                "handled": True,
            }

        except Exception as e:
            logger.error("webhook_handling_failed", error=str(e))
            raise PaymentError(f"Webhook handling failed: {e}") from e

    # Private helper methods

    def _create_mock_payment_intent(
        self,
        order_id: str,
        client_id: str,
        amount: Decimal,
        currency: str,
    ) -> PaymentIntent:
        """Create mock payment intent for development."""
        import uuid

        return PaymentIntent(
            id=f"pi_mock_{uuid.uuid4().hex[:16]}",
            order_id=order_id,
            client_id=client_id,
            amount=amount,
            currency=currency,
            status=PaymentIntentStatus.REQUIRES_PAYMENT,
            client_secret=f"pi_mock_secret_{uuid.uuid4().hex[:16]}",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

    def _create_mock_payment_details(
        self,
        payment_intent_id: str,
    ) -> PaymentDetails:
        """Create mock payment details for development."""
        return PaymentDetails(
            payment_id=payment_intent_id,
            amount=Decimal("1500.00"),
            currency="EUR",
            payment_method="card",
            last_four="4242",
            brand="visa",
        )

    def _map_stripe_status(self, status: str) -> PaymentIntentStatus:
        """Map Stripe status to internal status."""
        mapping = {
            "requires_payment_method": PaymentIntentStatus.REQUIRES_PAYMENT,
            "requires_confirmation": PaymentIntentStatus.REQUIRES_PAYMENT,
            "requires_action": PaymentIntentStatus.REQUIRES_ACTION,
            "processing": PaymentIntentStatus.PROCESSING,
            "succeeded": PaymentIntentStatus.SUCCEEDED,
            "canceled": PaymentIntentStatus.CANCELLED,
        }
        return mapping.get(status, PaymentIntentStatus.CREATED)

    def _map_refund_reason(self, reason: str) -> str:
        """Map internal reason to Stripe reason."""
        reason_mapping = {
            "duplicate": "duplicate",
            "fraudulent": "fraudulent",
            "customer_request": "requested_by_customer",
        }
        return reason_mapping.get(reason.lower(), "requested_by_customer")

    async def _handle_payment_succeeded(self, event_data: Any) -> None:
        """Handle successful payment webhook."""
        order_id = event_data.metadata.get("order_id")
        logger.info("payment_succeeded_webhook", order_id=order_id)
        # Update order status, send confirmation, etc.

    async def _handle_payment_failed(self, event_data: Any) -> None:
        """Handle failed payment webhook."""
        order_id = event_data.metadata.get("order_id")
        logger.warning("payment_failed_webhook", order_id=order_id)
        # Update order status, notify client, etc.

    async def _handle_refund(self, event_data: Any) -> None:
        """Handle refund webhook."""
        logger.info("refund_webhook", charge_id=event_data.id)
        # Update order status, etc.
