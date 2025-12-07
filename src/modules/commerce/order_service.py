"""
Order management service for luxury e-commerce.

Handles the complete order lifecycle from creation
to fulfillment with white-glove service options.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import InventoryError, NotFoundError, ValidationError
from src.core.logging import get_logger
from src.models.order import (
    FulfillmentType,
    Order,
    OrderItem,
    OrderStatus,
    OrderStatusHistory,
    PaymentStatus,
)

logger = get_logger(__name__)


class OrderService:
    """
    Service for luxury order management.

    Handles order creation, updates, fulfillment tracking,
    and white-glove delivery coordination.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_order(
        self,
        client_id: str,
        brand_id: str,
        items: list[dict[str, Any]],
        billing_address: dict[str, str],
        shipping_address: dict[str, str] | None = None,
        fulfillment_type: FulfillmentType = FulfillmentType.STANDARD_SHIPPING,
        is_gift: bool = False,
        gift_message: str | None = None,
        gift_wrapping: str | None = None,
        special_instructions: str | None = None,
        currency: str = "EUR",
    ) -> Order:
        """
        Create a new order.

        Args:
            client_id: Client placing the order
            brand_id: Brand for the order
            items: List of items [{variant_id, quantity, customization?}]
            billing_address: Billing address details
            shipping_address: Shipping address (defaults to billing)
            fulfillment_type: Delivery method
            is_gift: Whether this is a gift order
            gift_message: Personal message for gift
            gift_wrapping: Type of gift wrapping
            special_instructions: Special handling instructions
            currency: Order currency

        Returns:
            Created Order instance

        Raises:
            InventoryError: If items are not available
            ValidationError: If order data is invalid
        """
        # Validate items availability
        await self._validate_inventory(items)

        # Generate order number
        order_number = self._generate_order_number(brand_id)

        # Calculate totals
        subtotal = Decimal("0")
        order_items = []

        for item_data in items:
            # Get product details (simplified - would fetch from DB)
            variant = await self._get_variant(item_data["variant_id"])
            if not variant:
                raise NotFoundError(f"Variant {item_data['variant_id']} not found")

            quantity = item_data.get("quantity", 1)
            unit_price = variant["price"]
            item_total = unit_price * quantity

            order_item = OrderItem(
                variant_id=item_data["variant_id"],
                product_name=variant["product_name"],
                variant_name=variant["variant_name"],
                sku=variant["sku"],
                quantity=quantity,
                unit_price=unit_price,
                total_price=item_total,
                is_customized=bool(item_data.get("customization")),
                customization_details=item_data.get("customization"),
                is_gift_item=is_gift,
                gift_wrapping=gift_wrapping,
                gift_message=gift_message if is_gift else None,
            )
            order_items.append(order_item)
            subtotal += item_total

        # Calculate shipping, tax
        shipping_amount = self._calculate_shipping(fulfillment_type, subtotal)
        tax_amount = self._calculate_tax(subtotal, shipping_address or billing_address)
        total_amount = subtotal + shipping_amount + tax_amount

        # Use shipping address or default to billing
        ship_addr = shipping_address or billing_address

        # Create order
        order = Order(
            order_number=order_number,
            brand_id=brand_id,
            client_id=client_id,
            status=OrderStatus.PENDING,
            payment_status=PaymentStatus.PENDING,
            subtotal=subtotal,
            shipping_amount=shipping_amount,
            tax_amount=tax_amount,
            total_amount=total_amount,
            currency=currency,
            billing_name=billing_address.get("name"),
            billing_address_line1=billing_address.get("line1"),
            billing_address_line2=billing_address.get("line2"),
            billing_city=billing_address.get("city"),
            billing_state=billing_address.get("state"),
            billing_postal_code=billing_address.get("postal_code"),
            billing_country=billing_address.get("country"),
            shipping_name=ship_addr.get("name"),
            shipping_address_line1=ship_addr.get("line1"),
            shipping_address_line2=ship_addr.get("line2"),
            shipping_city=ship_addr.get("city"),
            shipping_state=ship_addr.get("state"),
            shipping_postal_code=ship_addr.get("postal_code"),
            shipping_country=ship_addr.get("country"),
            shipping_phone=ship_addr.get("phone"),
            shipping_instructions=special_instructions,
            fulfillment_type=fulfillment_type,
            is_gift=is_gift,
            gift_message=gift_message,
            gift_wrapping=gift_wrapping,
            is_insured=total_amount > 5000,
            insurance_value=total_amount if total_amount > 5000 else None,
        )

        # Add items to order
        for item in order_items:
            item.order_id = order.id
            order.items.append(item)

        self.session.add(order)
        await self.session.flush()

        # Record initial status
        await self._record_status_change(
            order_id=order.id,
            new_status=OrderStatus.PENDING,
            reason="Order created",
        )

        logger.info(
            "order_created",
            order_id=order.id,
            order_number=order_number,
            client_id=client_id,
            total=float(total_amount),
        )

        return order

    async def update_order_status(
        self,
        order_id: str,
        new_status: OrderStatus,
        reason: str | None = None,
        changed_by: str | None = None,
        tracking_number: str | None = None,
        carrier: str | None = None,
    ) -> Order:
        """
        Update order status with audit trail.

        Args:
            order_id: Order to update
            new_status: New status
            reason: Reason for change
            changed_by: User making the change
            tracking_number: Tracking number (for shipping)
            carrier: Shipping carrier

        Returns:
            Updated Order
        """
        order = await self._get_order(order_id)
        if not order:
            raise NotFoundError("Order not found")

        old_status = order.status
        order.status = new_status

        # Update timestamps based on status
        now = datetime.now(timezone.utc)
        if new_status == OrderStatus.CONFIRMED:
            order.confirmed_at = now
        elif new_status == OrderStatus.SHIPPED:
            order.shipped_at = now
            if tracking_number:
                order.tracking_number = tracking_number
            if carrier:
                order.carrier = carrier
        elif new_status == OrderStatus.DELIVERED:
            order.delivered_at = now
            order.actual_delivery_date = now
        elif new_status == OrderStatus.CANCELLED:
            order.cancelled_at = now

        # Record status change
        await self._record_status_change(
            order_id=order_id,
            previous_status=old_status,
            new_status=new_status,
            changed_by=changed_by,
            reason=reason,
        )

        await self.session.flush()

        logger.info(
            "order_status_updated",
            order_id=order_id,
            old_status=old_status.value,
            new_status=new_status.value,
        )

        return order

    async def get_order(self, order_id: str) -> Order | None:
        """Get order by ID."""
        return await self._get_order(order_id)

    async def get_order_by_number(self, order_number: str) -> Order | None:
        """Get order by order number."""
        result = await self.session.execute(
            select(Order).where(Order.order_number == order_number)
        )
        return result.scalar_one_or_none()

    async def get_client_orders(
        self,
        client_id: str,
        limit: int = 50,
        offset: int = 0,
        status_filter: list[OrderStatus] | None = None,
    ) -> list[Order]:
        """Get all orders for a client."""
        query = select(Order).where(Order.client_id == client_id)

        if status_filter:
            query = query.where(Order.status.in_(status_filter))

        query = query.order_by(Order.created_at.desc())
        query = query.offset(offset).limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def cancel_order(
        self,
        order_id: str,
        reason: str,
        cancelled_by: str,
    ) -> Order:
        """
        Cancel an order.

        Only possible for orders that haven't shipped.
        """
        order = await self._get_order(order_id)
        if not order:
            raise NotFoundError("Order not found")

        # Check if cancellation is allowed
        non_cancellable = {
            OrderStatus.SHIPPED,
            OrderStatus.OUT_FOR_DELIVERY,
            OrderStatus.DELIVERED,
            OrderStatus.CANCELLED,
        }
        if order.status in non_cancellable:
            raise ValidationError(
                f"Cannot cancel order in {order.status.value} status"
            )

        return await self.update_order_status(
            order_id=order_id,
            new_status=OrderStatus.CANCELLED,
            reason=reason,
            changed_by=cancelled_by,
        )

    async def add_tracking_info(
        self,
        order_id: str,
        carrier: str,
        tracking_number: str,
        tracking_url: str | None = None,
        estimated_delivery: datetime | None = None,
    ) -> Order:
        """Add shipping tracking information to order."""
        order = await self._get_order(order_id)
        if not order:
            raise NotFoundError("Order not found")

        order.carrier = carrier
        order.tracking_number = tracking_number
        order.tracking_url = tracking_url
        if estimated_delivery:
            order.estimated_delivery_date = estimated_delivery

        await self.session.flush()

        logger.info(
            "tracking_added",
            order_id=order_id,
            carrier=carrier,
            tracking_number=tracking_number,
        )

        return order

    async def get_order_history(self, order_id: str) -> list[OrderStatusHistory]:
        """Get complete status history for an order."""
        result = await self.session.execute(
            select(OrderStatusHistory)
            .where(OrderStatusHistory.order_id == order_id)
            .order_by(OrderStatusHistory.created_at.asc())
        )
        return list(result.scalars().all())

    # Private helper methods

    async def _get_order(self, order_id: str) -> Order | None:
        """Get order by ID."""
        result = await self.session.execute(
            select(Order).where(Order.id == order_id)
        )
        return result.scalar_one_or_none()

    async def _get_variant(self, variant_id: str) -> dict[str, Any] | None:
        """Get variant details. Simplified implementation."""
        # In production, would query ProductVariant
        return {
            "id": variant_id,
            "product_name": "Luxury Item",
            "variant_name": "Default",
            "sku": f"SKU-{variant_id[:8]}",
            "price": Decimal("1500.00"),
        }

    async def _validate_inventory(self, items: list[dict[str, Any]]) -> None:
        """Validate all items are available."""
        for item in items:
            # In production, check actual inventory
            variant_id = item.get("variant_id")
            if not variant_id:
                raise ValidationError("variant_id is required for each item")

    async def _record_status_change(
        self,
        order_id: str,
        new_status: OrderStatus,
        previous_status: OrderStatus | None = None,
        changed_by: str | None = None,
        reason: str | None = None,
    ) -> None:
        """Record status change in history."""
        history = OrderStatusHistory(
            order_id=order_id,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=changed_by,
            reason=reason,
        )
        self.session.add(history)

    def _generate_order_number(self, brand_id: str) -> str:
        """Generate unique order number."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        unique_id = str(uuid4())[:8].upper()
        return f"ORD-{timestamp}-{unique_id}"

    def _calculate_shipping(
        self,
        fulfillment_type: FulfillmentType,
        subtotal: Decimal,
    ) -> Decimal:
        """Calculate shipping cost."""
        # Complimentary shipping for luxury orders
        if subtotal >= 500:
            if fulfillment_type == FulfillmentType.WHITE_GLOVE:
                return Decimal("50.00")
            return Decimal("0.00")

        shipping_rates = {
            FulfillmentType.STANDARD_SHIPPING: Decimal("15.00"),
            FulfillmentType.EXPRESS_SHIPPING: Decimal("35.00"),
            FulfillmentType.WHITE_GLOVE: Decimal("100.00"),
            FulfillmentType.BOUTIQUE_PICKUP: Decimal("0.00"),
            FulfillmentType.PRIVATE_JET: Decimal("0.00"),  # Custom pricing
        }
        return shipping_rates.get(fulfillment_type, Decimal("15.00"))

    def _calculate_tax(
        self,
        subtotal: Decimal,
        address: dict[str, str],
    ) -> Decimal:
        """Calculate tax based on shipping address."""
        country = address.get("country", "").upper()

        # EU VAT rates (simplified)
        eu_vat_rates = {
            "FR": Decimal("0.20"),
            "DE": Decimal("0.19"),
            "IT": Decimal("0.22"),
            "ES": Decimal("0.21"),
            "UK": Decimal("0.20"),
            "GB": Decimal("0.20"),
        }

        vat_rate = eu_vat_rates.get(country, Decimal("0.20"))
        return subtotal * vat_rate
