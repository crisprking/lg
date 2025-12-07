"""
Client models for luxury fashion clienteling.

Supports VIP client management, preferences tracking,
purchase history, and personalized service delivery.
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    Boolean,
    Date,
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


class ClientTier(str, Enum):
    """Client loyalty/VIP tier levels."""

    STANDARD = "standard"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"
    PRIVATE = "private"  # Top-tier invitation-only clients


class ClientStatus(str, Enum):
    """Client account status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    PROSPECT = "prospect"
    VIP = "vip"
    SUSPENDED = "suspended"


class ContactPreference(str, Enum):
    """Preferred contact method."""

    EMAIL = "email"
    PHONE = "phone"
    WHATSAPP = "whatsapp"
    SMS = "sms"
    PERSONAL_SHOPPER = "personal_shopper"
    NO_CONTACT = "no_contact"


class Client(AuditableModel):
    """
    Luxury client/customer entity.

    Represents a high-net-worth individual with
    complete profile and relationship tracking.
    """

    __tablename__ = "clients"

    # Basic Information
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(50))
    phone_country_code: Mapped[str | None] = mapped_column(String(10))

    # Demographics
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String(50))
    nationality: Mapped[str | None] = mapped_column(String(100))
    language_preference: Mapped[str] = mapped_column(String(10), default="en")

    # Address
    address_line1: Mapped[str | None] = mapped_column(String(255))
    address_line2: Mapped[str | None] = mapped_column(String(255))
    city: Mapped[str | None] = mapped_column(String(100))
    state_province: Mapped[str | None] = mapped_column(String(100))
    postal_code: Mapped[str | None] = mapped_column(String(20))
    country: Mapped[str | None] = mapped_column(String(100))

    # Additional Addresses (shipping, vacation homes, etc.)
    additional_addresses: Mapped[list | None] = mapped_column(JSONB)

    # Status & Tier
    status: Mapped[ClientStatus] = mapped_column(
        SQLEnum(ClientStatus),
        default=ClientStatus.ACTIVE,
    )
    tier: Mapped[ClientTier] = mapped_column(
        SQLEnum(ClientTier),
        default=ClientTier.STANDARD,
    )
    tier_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Contact Preferences
    contact_preference: Mapped[ContactPreference] = mapped_column(
        SQLEnum(ContactPreference),
        default=ContactPreference.EMAIL,
    )
    marketing_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    sms_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    call_consent: Mapped[bool] = mapped_column(Boolean, default=False)

    # Financial Metrics
    lifetime_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    average_order_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    total_orders: Mapped[int] = mapped_column(Integer, default=0)
    last_purchase_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationship Management
    assigned_advisor_id: Mapped[str | None] = mapped_column(String(100))
    acquisition_source: Mapped[str | None] = mapped_column(String(100))
    acquisition_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    referral_client_id: Mapped[str | None] = mapped_column(ForeignKey("clients.id"))

    # Social & Professional
    profession: Mapped[str | None] = mapped_column(String(255))
    company: Mapped[str | None] = mapped_column(String(255))
    linkedin_url: Mapped[str | None] = mapped_column(String(500))
    instagram_handle: Mapped[str | None] = mapped_column(String(100))

    # Notes & Tags
    internal_notes: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))

    # Authentication
    auth_user_id: Mapped[str | None] = mapped_column(String(100), unique=True)
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Brand Associations (for multi-brand platform)
    preferred_brands: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    brand_relationships: Mapped[dict | None] = mapped_column(JSONB)
    # {brand_id: {tier, advisor_id, lifetime_value, notes}}

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    profile: Mapped["ClientProfile"] = relationship(
        "ClientProfile",
        back_populates="client",
        uselist=False,
    )
    preferences: Mapped["ClientPreferences"] = relationship(
        "ClientPreferences",
        back_populates="client",
        uselist=False,
    )

    @property
    def full_name(self) -> str:
        """Get client's full name."""
        return f"{self.first_name} {self.last_name}"

    def __repr__(self) -> str:
        return f"<Client(id={self.id}, email={self.email})>"


class ClientProfile(AuditableModel):
    """
    Extended client profile for personalization.

    Captures lifestyle, preferences, and special occasions
    for AI-powered recommendation and clienteling.
    """

    __tablename__ = "client_profiles"

    client_id: Mapped[str] = mapped_column(
        ForeignKey("clients.id"),
        nullable=False,
        unique=True,
    )

    # Style Profile
    style_archetype: Mapped[str | None] = mapped_column(String(100))
    # e.g., "Classic Elegance", "Modern Minimalist", "Bold Statement"

    preferred_colors: Mapped[list[str] | None] = mapped_column(ARRAY(String(50)))
    avoided_colors: Mapped[list[str] | None] = mapped_column(ARRAY(String(50)))
    preferred_materials: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    preferred_silhouettes: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))

    # Sizing Information
    clothing_size_eu: Mapped[str | None] = mapped_column(String(20))
    clothing_size_us: Mapped[str | None] = mapped_column(String(20))
    shoe_size_eu: Mapped[str | None] = mapped_column(String(10))
    shoe_size_us: Mapped[str | None] = mapped_column(String(10))
    ring_size: Mapped[str | None] = mapped_column(String(10))
    measurements: Mapped[dict | None] = mapped_column(JSONB)
    # {bust, waist, hip, height, arm_length, etc.}

    # Lifestyle & Interests
    lifestyle_interests: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    # e.g., ["yacht", "art_collecting", "horses", "travel", "wine"]

    travel_frequency: Mapped[str | None] = mapped_column(String(50))
    favorite_destinations: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    club_memberships: Mapped[list[str] | None] = mapped_column(ARRAY(String(255)))

    # Social Calendar
    regular_events: Mapped[list[str] | None] = mapped_column(ARRAY(String(255)))
    # e.g., ["Art Basel", "Monaco Grand Prix", "Met Gala"]

    # Wardrobe Insights
    wardrobe_size: Mapped[str | None] = mapped_column(String(50))
    # e.g., "extensive", "curated", "minimalist"

    rotation_preference: Mapped[str | None] = mapped_column(String(50))
    # e.g., "seasonal_refresh", "investment_pieces", "trend_conscious"

    # Purchase Behavior
    purchase_motivations: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    # e.g., ["self_reward", "special_occasion", "collection_building"]

    decision_style: Mapped[str | None] = mapped_column(String(50))
    # e.g., "deliberate", "impulse", "research_driven"

    price_sensitivity: Mapped[str | None] = mapped_column(String(50))
    # e.g., "value_focused", "price_agnostic", "investment_minded"

    # AI-Generated Insights
    ai_style_summary: Mapped[str | None] = mapped_column(Text)
    ai_recommendations_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    ai_profile_vector: Mapped[list | None] = mapped_column(JSONB)  # Embedding vector

    # Profile Completeness
    completeness_score: Mapped[int] = mapped_column(Integer, default=0)  # 0-100
    last_profile_update: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    client: Mapped["Client"] = relationship("Client", back_populates="profile")

    def __repr__(self) -> str:
        return f"<ClientProfile(id={self.id}, client_id={self.client_id})>"


class ClientPreferences(AuditableModel):
    """
    Client communication and service preferences.
    """

    __tablename__ = "client_preferences"

    client_id: Mapped[str] = mapped_column(
        ForeignKey("clients.id"),
        nullable=False,
        unique=True,
    )

    # Communication Preferences
    preferred_contact_time: Mapped[str | None] = mapped_column(String(100))
    # e.g., "morning", "afternoon", "evening", "weekends_only"

    timezone: Mapped[str] = mapped_column(String(50), default="UTC")
    do_not_disturb_dates: Mapped[list | None] = mapped_column(JSONB)

    # Shopping Preferences
    preferred_boutique_locations: Mapped[list[str] | None] = mapped_column(ARRAY(String(255)))
    prefer_private_appointments: Mapped[bool] = mapped_column(Boolean, default=False)
    prefer_home_visits: Mapped[bool] = mapped_column(Boolean, default=False)

    # Delivery Preferences
    preferred_shipping_method: Mapped[str | None] = mapped_column(String(100))
    requires_signature: Mapped[bool] = mapped_column(Boolean, default=True)
    gift_wrapping_preference: Mapped[str | None] = mapped_column(String(100))
    special_packaging_notes: Mapped[str | None] = mapped_column(Text)

    # Payment Preferences
    preferred_payment_method: Mapped[str | None] = mapped_column(String(100))
    preferred_currency: Mapped[str] = mapped_column(String(3), default="EUR")
    requires_invoice: Mapped[bool] = mapped_column(Boolean, default=False)

    # Notification Preferences
    notify_new_arrivals: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_waitlist_available: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_private_sales: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_events: Mapped[bool] = mapped_column(Boolean, default=True)

    # Special Occasions
    special_occasions: Mapped[list | None] = mapped_column(JSONB)
    # [{type: "birthday", date: "...", notes: "..."}, {type: "anniversary", ...}]

    # Gift Recipients (for gift suggestions)
    gift_recipients: Mapped[list | None] = mapped_column(JSONB)
    # [{name, relationship, preferences, occasions}]

    # Service Notes
    service_notes: Mapped[str | None] = mapped_column(Text)
    allergies_sensitivities: Mapped[str | None] = mapped_column(Text)

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    client: Mapped["Client"] = relationship("Client", back_populates="preferences")

    def __repr__(self) -> str:
        return f"<ClientPreferences(id={self.id}, client_id={self.client_id})>"


class ClientInteraction(AuditableModel):
    """
    Track all interactions with clients for relationship building.
    """

    __tablename__ = "client_interactions"

    client_id: Mapped[str] = mapped_column(
        ForeignKey("clients.id"),
        nullable=False,
        index=True,
    )

    # Interaction Details
    interaction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # e.g., "call", "email", "store_visit", "event", "purchase", "consultation"

    channel: Mapped[str | None] = mapped_column(String(50))
    # e.g., "boutique", "online", "phone", "whatsapp"

    location: Mapped[str | None] = mapped_column(String(255))
    advisor_id: Mapped[str | None] = mapped_column(String(100))

    # Content
    subject: Mapped[str | None] = mapped_column(String(255))
    summary: Mapped[str | None] = mapped_column(Text)
    outcome: Mapped[str | None] = mapped_column(String(100))
    # e.g., "sale", "wishlist_added", "follow_up_needed", "no_action"

    # Duration
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_minutes: Mapped[int | None] = mapped_column(Integer)

    # Related Entities
    related_order_id: Mapped[str | None] = mapped_column(String(100))
    related_product_ids: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    related_event_id: Mapped[str | None] = mapped_column(String(100))

    # Sentiment & Analysis
    client_sentiment: Mapped[str | None] = mapped_column(String(50))
    # e.g., "positive", "neutral", "negative", "delighted"

    ai_summary: Mapped[str | None] = mapped_column(Text)
    ai_action_items: Mapped[list | None] = mapped_column(JSONB)

    # Follow-up
    follow_up_required: Mapped[bool] = mapped_column(Boolean, default=False)
    follow_up_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    follow_up_notes: Mapped[str | None] = mapped_column(Text)

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    def __repr__(self) -> str:
        return f"<ClientInteraction(id={self.id}, type={self.interaction_type})>"
