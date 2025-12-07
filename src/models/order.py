"""
Order models for luxury e-commerce.

Supports:
- High-value order processing
- White-glove delivery
- Multi-currency support
- Special packaging and gift services
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditableModel


class OrderStatus(str, Enum):
    """Order lifecycle status."""

    PENDING = "pending"
    CONFIRMED = "confirmed"
    PAYMENT_PROCESSING = "payment_processing"
    PAYMENT_FAILED = "payment_failed"
    PREPARING = "preparing"
    QUALITY_CHECK = "quality_check"
    READY_TO_SHIP = "ready_to_ship"
    SHIPPED = "shipped"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"
    REFUNDED = "refunded"


class PaymentStatus(str, Enum):
    """Payment processing status."""

    PENDING = "pending"
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    PARTIALLY_REFUNDED = "partially_refunded"
    REFUNDED = "refunded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FulfillmentType(str, Enum):
    """Order fulfillment method."""

    STANDARD_SHIPPING = "standard_shipping"
    EXPRESS_SHIPPING = "express_shipping"
    WHITE_GLOVE = "white_glove"  # Hand-delivered by concierge
    BOUTIQUE_PICKUP = "boutique_pickup"
    PRIVATE_JET = "private_jet"  # For ultra-VIP clients


class Order(AuditableModel):
    """
    Luxury order entity.

    Handles high-value transactions with comprehensive
    tracking and white-glove service options.
    """

    __tablename__ = "orders"

    # Order Identification
    order_number: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id"), nullable=False, index=True)
    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id"), nullable=False, index=True)

    # Status
    status: Mapped[OrderStatus] = mapped_column(
        SQLEnum(OrderStatus),
        default=OrderStatus.PENDING,
    )
    payment_status: Mapped[PaymentStatus] = mapped_column(
        SQLEnum(PaymentStatus),
        default=PaymentStatus.PENDING,
    )

    # Pricing (all amounts in order currency)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    discount_code: Mapped[str | None] = mapped_column(String(50))
    shipping_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    # Currency
    currency: Mapped[str] = mapped_column(String(3), default="EUR")
    exchange_rate: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))  # If not EUR

    # Payment Details
    payment_method: Mapped[str | None] = mapped_column(String(50))
    payment_gateway: Mapped[str | None] = mapped_column(String(50))
    payment_transaction_id: Mapped[str | None] = mapped_column(String(255))
    payment_metadata: Mapped[dict | None] = mapped_column(JSONB)

    # Billing Address
    billing_name: Mapped[str | None] = mapped_column(String(255))
    billing_address_line1: Mapped[str | None] = mapped_column(String(255))
    billing_address_line2: Mapped[str | None] = mapped_column(String(255))
    billing_city: Mapped[str | None] = mapped_column(String(100))
    billing_state: Mapped[str | None] = mapped_column(String(100))
    billing_postal_code: Mapped[str | None] = mapped_column(String(20))
    billing_country: Mapped[str | None] = mapped_column(String(100))

    # Shipping Address
    shipping_name: Mapped[str | None] = mapped_column(String(255))
    shipping_address_line1: Mapped[str | None] = mapped_column(String(255))
    shipping_address_line2: Mapped[str | None] = mapped_column(String(255))
    shipping_city: Mapped[str | None] = mapped_column(String(100))
    shipping_state: Mapped[str | None] = mapped_column(String(100))
    shipping_postal_code: Mapped[str | None] = mapped_column(String(20))
    shipping_country: Mapped[str | None] = mapped_column(String(100))
    shipping_phone: Mapped[str | None] = mapped_column(String(50))
    shipping_instructions: Mapped[str | None] = mapped_column(Text)

    # Fulfillment
    fulfillment_type: Mapped[FulfillmentType] = mapped_column(
        SQLEnum(FulfillmentType),
        default=FulfillmentType.STANDARD_SHIPPING,
    )
    fulfillment_boutique_id: Mapped[str | None] = mapped_column(String(100))
    estimated_delivery_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    actual_delivery_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Tracking
    carrier: Mapped[str | None] = mapped_column(String(100))
    tracking_number: Mapped[str | None] = mapped_column(String(255))
    tracking_url: Mapped[str | None] = mapped_column(String(500))

    # Special Services
    is_gift: Mapped[bool] = mapped_column(Boolean, default=False)
    gift_message: Mapped[str | None] = mapped_column(Text)
    gift_wrapping: Mapped[str | None] = mapped_column(String(100))
    gift_recipient_name: Mapped[str | None] = mapped_column(String(255))
    special_packaging: Mapped[bool] = mapped_column(Boolean, default=False)
    special_packaging_notes: Mapped[str | None] = mapped_column(Text)

    # Insurance (for high-value items)
    is_insured: Mapped[bool] = mapped_column(Boolean, default=True)
    insurance_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))

    # Source & Attribution
    order_source: Mapped[str | None] = mapped_column(String(50))
    # e.g., "web", "boutique", "phone", "personal_shopper"

    attributed_advisor_id: Mapped[str | None] = mapped_column(String(100))
    campaign_id: Mapped[str | None] = mapped_column(String(100))

    # Internal Notes
    internal_notes: Mapped[str | None] = mapped_column(Text)
    client_notes: Mapped[str | None] = mapped_column(Text)  # Notes from client

    # Timestamps
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    items: Mapped[list["OrderItem"]] = relationship("OrderItem", back_populates="order")

    def __repr__(self) -> str:
        return f"<Order(id={self.id}, number={self.order_number})>"


class OrderItem(AuditableModel):
    """
    Individual item within an order.
    """

    __tablename__ = "order_items"

    # Associations
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), nullable=False, index=True)
    variant_id: Mapped[str] = mapped_column(
        ForeignKey("product_variants.id"),
        nullable=False,
    )

    # Product Snapshot (preserved at time of order)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    variant_name: Mapped[str] = mapped_column(String(255), nullable=False)
    sku: Mapped[str] = mapped_column(String(100), nullable=False)
    product_snapshot: Mapped[dict | None] = mapped_column(JSONB)  # Full product details

    # Quantity & Pricing
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    # Customization
    is_customized: Mapped[bool] = mapped_column(Boolean, default=False)
    customization_details: Mapped[dict | None] = mapped_column(JSONB)
    # e.g., {monogram: "JD", color: "custom_blue", ...}
    customization_fee: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    # Made-to-Order
    is_made_to_order: Mapped[bool] = mapped_column(Boolean, default=False)
    estimated_production_days: Mapped[int | None] = mapped_column(Integer)
    production_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    production_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Authenticity
    authenticity_id: Mapped[str | None] = mapped_column(
        ForeignKey("product_authenticity.id"),
    )
    serial_number: Mapped[str | None] = mapped_column(String(100))

    # Fulfillment Status
    fulfillment_status: Mapped[str | None] = mapped_column(String(50))
    # e.g., "pending", "allocated", "preparing", "shipped"

    # Gift Options
    is_gift_item: Mapped[bool] = mapped_column(Boolean, default=False)
    gift_wrapping: Mapped[str | None] = mapped_column(String(100))
    gift_message: Mapped[str | None] = mapped_column(Text)

    # Notes
    notes: Mapped[str | None] = mapped_column(Text)

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    order: Mapped["Order"] = relationship("Order", back_populates="items")

    def __repr__(self) -> str:
        return f"<OrderItem(id={self.id}, sku={self.sku})>"


class OrderStatusHistory(AuditableModel):
    """
    Track order status changes for audit trail.
    """

    __tablename__ = "order_status_history"

    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), nullable=False, index=True)
    previous_status: Mapped[OrderStatus | None] = mapped_column(SQLEnum(OrderStatus))
    new_status: Mapped[OrderStatus] = mapped_column(SQLEnum(OrderStatus), nullable=False)
    changed_by: Mapped[str | None] = mapped_column(String(100))
    reason: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    def __repr__(self) -> str:
        return f"<OrderStatusHistory(order_id={self.order_id}, status={self.new_status})>"
