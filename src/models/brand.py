"""
Brand and organization models for luxury fashion houses.
"""

from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum as SQLEnum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditableModel

if TYPE_CHECKING:
    from src.models.product import Product
    from src.models.user import User


class BrandTier(str, Enum):
    """Subscription tier for brands on the platform."""

    HERITAGE = "heritage"  # €50,000/month - 1-5 brands
    ATELIER = "atelier"  # €150,000/month - 6-20 brands
    MAISON = "maison"  # €500,000/month - full conglomerate


class BrandCategory(str, Enum):
    """Primary category of the luxury brand."""

    LEATHER_GOODS = "leather_goods"
    FASHION = "fashion"
    JEWELRY = "jewelry"
    WATCHES = "watches"
    PERFUME = "perfume"
    ACCESSORIES = "accessories"
    HOME = "home"
    MULTI_CATEGORY = "multi_category"


class Brand(AuditableModel):
    """
    Luxury brand/maison entity.

    Represents a single brand like Hermès, Bottega Veneta, etc.
    Brands can be part of a parent organization (conglomerate).
    """

    __tablename__ = "brands"

    # Basic Information
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    legal_name: Mapped[str | None] = mapped_column(String(500))
    founded_year: Mapped[int | None] = mapped_column(Integer)
    country_of_origin: Mapped[str | None] = mapped_column(String(100))

    # Description & Heritage
    description: Mapped[str | None] = mapped_column(Text)
    heritage_story: Mapped[str | None] = mapped_column(Text)
    craftsmanship_philosophy: Mapped[str | None] = mapped_column(Text)

    # Categorization
    category: Mapped[BrandCategory] = mapped_column(
        SQLEnum(BrandCategory),
        default=BrandCategory.MULTI_CATEGORY,
    )
    tier: Mapped[BrandTier] = mapped_column(
        SQLEnum(BrandTier),
        default=BrandTier.HERITAGE,
    )

    # Branding Assets
    logo_url: Mapped[str | None] = mapped_column(String(500))
    primary_color: Mapped[str | None] = mapped_column(String(7))  # Hex color
    secondary_color: Mapped[str | None] = mapped_column(String(7))
    brand_guidelines: Mapped[dict | None] = mapped_column(JSONB)

    # Contact & Location
    headquarters_address: Mapped[str | None] = mapped_column(Text)
    contact_email: Mapped[str | None] = mapped_column(String(255))
    website_url: Mapped[str | None] = mapped_column(String(500))

    # Parent Organization (for conglomerates like LVMH, Kering)
    parent_organization_id: Mapped[str | None] = mapped_column(
        ForeignKey("organizations.id"),
        nullable=True,
    )

    # Platform Settings
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    blockchain_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    ai_clienteling_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    # API Configuration
    api_key_hash: Mapped[str | None] = mapped_column(String(255))
    webhook_url: Mapped[str | None] = mapped_column(String(500))
    webhook_secret_hash: Mapped[str | None] = mapped_column(String(255))

    # Metadata
    settings: Mapped[dict | None] = mapped_column(JSONB, default=dict)
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    products: Mapped[list["Product"]] = relationship("Product", back_populates="brand")
    users: Mapped[list["User"]] = relationship("User", back_populates="brand")

    def __repr__(self) -> str:
        return f"<Brand(id={self.id}, name={self.name})>"


class Organization(AuditableModel):
    """
    Parent organization/conglomerate.

    Examples: LVMH, Kering, Richemont
    """

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    logo_url: Mapped[str | None] = mapped_column(String(500))
    website_url: Mapped[str | None] = mapped_column(String(500))
    tier: Mapped[BrandTier] = mapped_column(
        SQLEnum(BrandTier),
        default=BrandTier.MAISON,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    settings: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    brands: Mapped[list["Brand"]] = relationship(
        "Brand",
        foreign_keys="Brand.parent_organization_id",
    )

    def __repr__(self) -> str:
        return f"<Organization(id={self.id}, name={self.name})>"
