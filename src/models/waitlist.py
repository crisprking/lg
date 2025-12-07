"""
Waitlist models for exclusive product access.

Manages waitlists for:
- High-demand products (Birkin, Kelly, etc.)
- Limited editions
- New releases
- Private sales
"""

from datetime import datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import AuditableModel


class WaitlistStatus(str, Enum):
    """Status of waitlist entry."""

    ACTIVE = "active"
    OFFERED = "offered"  # Product offered to client
    ACCEPTED = "accepted"  # Client accepted offer
    DECLINED = "declined"  # Client declined offer
    EXPIRED = "expired"  # Offer expired
    FULFILLED = "fulfilled"  # Purchase completed
    CANCELLED = "cancelled"


class WaitlistPriority(str, Enum):
    """Priority level for waitlist allocation."""

    STANDARD = "standard"
    ELEVATED = "elevated"
    HIGH = "high"
    VIP = "vip"
    PRIORITY = "priority"  # Top priority


class WaitlistEntry(AuditableModel):
    """
    Client waitlist entry for a specific product.
    """

    __tablename__ = "waitlist_entries"

    # Associations
    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    variant_id: Mapped[str | None] = mapped_column(ForeignKey("product_variants.id"))
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id"), nullable=False, index=True)

    # Status
    status: Mapped[WaitlistStatus] = mapped_column(
        SQLEnum(WaitlistStatus),
        default=WaitlistStatus.ACTIVE,
    )
    priority: Mapped[WaitlistPriority] = mapped_column(
        SQLEnum(WaitlistPriority),
        default=WaitlistPriority.STANDARD,
    )
    position: Mapped[int | None] = mapped_column(Integer)

    # Preferences
    preferred_color: Mapped[str | None] = mapped_column(String(100))
    preferred_material: Mapped[str | None] = mapped_column(String(100))
    preferred_size: Mapped[str | None] = mapped_column(String(50))
    preferred_hardware: Mapped[str | None] = mapped_column(String(100))
    flexible_on_specs: Mapped[bool] = mapped_column(Boolean, default=False)
    additional_preferences: Mapped[dict | None] = mapped_column(JSONB)

    # Timeframe
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    needed_by_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_gift: Mapped[bool] = mapped_column(Boolean, default=False)
    occasion: Mapped[str | None] = mapped_column(String(255))

    # Offer Management
    offered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    offer_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    offer_response_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    offer_notes: Mapped[str | None] = mapped_column(Text)

    # If offered a specific variant
    offered_variant_id: Mapped[str | None] = mapped_column(String(100))

    # Fulfillment
    fulfilled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    order_id: Mapped[str | None] = mapped_column(String(100))

    # Advisor Assignment
    assigned_advisor_id: Mapped[str | None] = mapped_column(String(100))
    advisor_notes: Mapped[str | None] = mapped_column(Text)

    # Client Notes
    client_notes: Mapped[str | None] = mapped_column(Text)

    # Scoring (for allocation algorithm)
    allocation_score: Mapped[int] = mapped_column(Integer, default=0)
    score_factors: Mapped[dict | None] = mapped_column(JSONB)
    # e.g., {loyalty_years: 10, lifetime_value: 100, purchase_frequency: 20}

    # History
    status_history: Mapped[list | None] = mapped_column(JSONB)

    # Notification
    last_notification_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notification_count: Mapped[int] = mapped_column(Integer, default=0)

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    def __repr__(self) -> str:
        return f"<WaitlistEntry(id={self.id}, client_id={self.client_id}, status={self.status})>"


class WaitlistAllocationRule(AuditableModel):
    """
    Rules for automatic waitlist allocation.
    """

    __tablename__ = "waitlist_allocation_rules"

    # Association
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id"), nullable=False, index=True)
    product_id: Mapped[str | None] = mapped_column(ForeignKey("products.id"))

    # Rule Configuration
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    priority_order: Mapped[int] = mapped_column(Integer, default=0)

    # Scoring Weights
    scoring_weights: Mapped[dict] = mapped_column(JSONB, nullable=False)
    # {
    #   "client_tier": 30,
    #   "lifetime_value": 25,
    #   "wait_time": 20,
    #   "purchase_frequency": 15,
    #   "referrals": 10
    # }

    # Constraints
    min_client_tier: Mapped[str | None] = mapped_column(String(50))
    min_lifetime_value: Mapped[int | None] = mapped_column(Integer)
    require_purchase_history: Mapped[bool] = mapped_column(Boolean, default=False)

    # Allocation Settings
    max_offers_per_allocation: Mapped[int] = mapped_column(Integer, default=3)
    offer_validity_hours: Mapped[int] = mapped_column(Integer, default=48)
    auto_allocate: Mapped[bool] = mapped_column(Boolean, default=False)

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    def __repr__(self) -> str:
        return f"<WaitlistAllocationRule(id={self.id}, name={self.name})>"
