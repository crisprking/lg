"""
Product models for luxury fashion items.

Supports:
- Product catalog with variants
- Blockchain authenticity certificates
- Craftsmanship tracking
- Limited edition management
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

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

if TYPE_CHECKING:
    from src.models.brand import Brand


class ProductCategory(str, Enum):
    """Product category classification."""

    BAG = "bag"
    WALLET = "wallet"
    BELT = "belt"
    SHOES = "shoes"
    CLOTHING = "clothing"
    SCARF = "scarf"
    JEWELRY = "jewelry"
    WATCH = "watch"
    FRAGRANCE = "fragrance"
    HOME_DECOR = "home_decor"
    ACCESSORIES = "accessories"
    OTHER = "other"


class ProductStatus(str, Enum):
    """Product availability status."""

    DRAFT = "draft"
    ACTIVE = "active"
    DISCONTINUED = "discontinued"
    COMING_SOON = "coming_soon"
    WAITLIST_ONLY = "waitlist_only"
    INVITATION_ONLY = "invitation_only"


class MaterialType(str, Enum):
    """Primary material types for luxury goods."""

    LEATHER_TOGO = "leather_togo"
    LEATHER_EPSOM = "leather_epsom"
    LEATHER_CLEMENCE = "leather_clemence"
    LEATHER_SWIFT = "leather_swift"
    LEATHER_BOX = "leather_box"
    LEATHER_CHEVRE = "leather_chevre"
    LEATHER_OSTRICH = "leather_ostrich"
    LEATHER_CROCODILE = "leather_crocodile"
    LEATHER_INTRECCIATO = "leather_intrecciato"  # Bottega's signature weave
    SILK = "silk"
    CASHMERE = "cashmere"
    WOOL = "wool"
    COTTON = "cotton"
    GOLD = "gold"
    PLATINUM = "platinum"
    SILVER = "silver"
    DIAMOND = "diamond"
    OTHER = "other"


class Product(AuditableModel):
    """
    Base product model for luxury items.

    Represents the product template (e.g., Birkin 25, Jodie bag)
    with variants representing specific configurations.
    """

    __tablename__ = "products"

    # Basic Information
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    sku_prefix: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    short_description: Mapped[str | None] = mapped_column(String(500))

    # Brand Association
    brand_id: Mapped[str] = mapped_column(
        ForeignKey("brands.id"),
        nullable=False,
        index=True,
    )

    # Categorization
    category: Mapped[ProductCategory] = mapped_column(
        SQLEnum(ProductCategory),
        default=ProductCategory.OTHER,
    )
    subcategory: Mapped[str | None] = mapped_column(String(100))
    collection: Mapped[str | None] = mapped_column(String(255))  # e.g., "Fall/Winter 2024"
    line: Mapped[str | None] = mapped_column(String(255))  # e.g., "Kelly", "Birkin"

    # Pricing
    base_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="EUR")
    price_on_request: Mapped[bool] = mapped_column(Boolean, default=False)

    # Availability
    status: Mapped[ProductStatus] = mapped_column(
        SQLEnum(ProductStatus),
        default=ProductStatus.DRAFT,
    )
    is_limited_edition: Mapped[bool] = mapped_column(Boolean, default=False)
    limited_edition_count: Mapped[int | None] = mapped_column(Integer)
    is_customizable: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_consultation: Mapped[bool] = mapped_column(Boolean, default=False)

    # Dimensions & Weight
    dimensions: Mapped[dict | None] = mapped_column(JSONB)  # {height, width, depth, unit}
    weight_grams: Mapped[int | None] = mapped_column(Integer)

    # Materials & Craftsmanship
    primary_material: Mapped[MaterialType | None] = mapped_column(SQLEnum(MaterialType))
    materials_description: Mapped[str | None] = mapped_column(Text)
    craftsmanship_hours: Mapped[int | None] = mapped_column(Integer)  # Hours to create
    artisan_signature: Mapped[bool] = mapped_column(Boolean, default=False)

    # Media
    primary_image_url: Mapped[str | None] = mapped_column(String(500))
    gallery_urls: Mapped[list[str] | None] = mapped_column(ARRAY(String(500)))
    video_url: Mapped[str | None] = mapped_column(String(500))
    ar_model_url: Mapped[str | None] = mapped_column(String(500))  # For AR try-on

    # SEO & Marketing
    seo_title: Mapped[str | None] = mapped_column(String(255))
    seo_description: Mapped[str | None] = mapped_column(String(500))
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))

    # Platform Settings
    is_searchable: Mapped[bool] = mapped_column(Boolean, default=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    # Authentication
    blockchain_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    # Metadata
    specifications: Mapped[dict | None] = mapped_column(JSONB)
    care_instructions: Mapped[str | None] = mapped_column(Text)
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    brand: Mapped["Brand"] = relationship("Brand", back_populates="products")
    variants: Mapped[list["ProductVariant"]] = relationship(
        "ProductVariant",
        back_populates="product",
    )

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, name={self.name}, brand_id={self.brand_id})>"


class ProductVariant(AuditableModel):
    """
    Specific variant of a product.

    e.g., Birkin 25 in Togo leather, Noir color, Palladium hardware
    """

    __tablename__ = "product_variants"

    # Product Association
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # Variant Identification
    sku: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Variant Attributes
    color: Mapped[str | None] = mapped_column(String(100))  # e.g., "Noir", "Gold"
    color_code: Mapped[str | None] = mapped_column(String(50))  # Internal color code
    size: Mapped[str | None] = mapped_column(String(50))  # e.g., "25", "30", "35" for bags
    material: Mapped[MaterialType | None] = mapped_column(SQLEnum(MaterialType))
    hardware: Mapped[str | None] = mapped_column(String(100))  # e.g., "Palladium", "Gold"

    # Pricing (can override base product price)
    price_override: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    price_adjustment: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # +/- from base

    # Inventory
    quantity_available: Mapped[int] = mapped_column(Integer, default=0)
    quantity_reserved: Mapped[int] = mapped_column(Integer, default=0)
    low_stock_threshold: Mapped[int] = mapped_column(Integer, default=5)

    # Availability
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    available_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    discontinue_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Media
    image_urls: Mapped[list[str] | None] = mapped_column(ARRAY(String(500)))

    # Variant-specific Metadata
    attributes: Mapped[dict | None] = mapped_column(JSONB)  # Additional attributes
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="variants")
    authenticity_records: Mapped[list["ProductAuthenticity"]] = relationship(
        "ProductAuthenticity",
        back_populates="variant",
    )

    @property
    def final_price(self) -> Decimal:
        """Calculate final price considering overrides and adjustments."""
        if self.price_override:
            return self.price_override
        base = self.product.base_price
        if self.price_adjustment:
            return base + self.price_adjustment
        return base

    def __repr__(self) -> str:
        return f"<ProductVariant(id={self.id}, sku={self.sku})>"


class ProductAuthenticity(AuditableModel):
    """
    Blockchain-verified authenticity record for individual items.

    Each physical item gets a unique authenticity certificate
    stored on-chain with full provenance tracking.
    """

    __tablename__ = "product_authenticity"

    # Item Identification
    variant_id: Mapped[str] = mapped_column(
        ForeignKey("product_variants.id"),
        nullable=False,
        index=True,
    )
    serial_number: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    nfc_chip_id: Mapped[str | None] = mapped_column(String(255), unique=True)

    # Blockchain Record
    blockchain_tx_hash: Mapped[str | None] = mapped_column(String(255), unique=True)
    blockchain_token_id: Mapped[str | None] = mapped_column(String(255))
    blockchain_contract_address: Mapped[str | None] = mapped_column(String(255))
    blockchain_network: Mapped[str | None] = mapped_column(String(50))

    # Digital Certificate
    certificate_url: Mapped[str | None] = mapped_column(String(500))
    certificate_hash: Mapped[str | None] = mapped_column(String(255))

    # Craftsmanship Details
    artisan_id: Mapped[str | None] = mapped_column(String(100))
    artisan_name: Mapped[str | None] = mapped_column(String(255))
    atelier_location: Mapped[str | None] = mapped_column(String(255))
    production_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    production_duration_hours: Mapped[int | None] = mapped_column(Integer)

    # Materials Provenance
    materials_origin: Mapped[dict | None] = mapped_column(JSONB)
    # e.g., {"leather": {"tannery": "...", "country": "...", "certification": "..."}}

    # Ownership History
    current_owner_id: Mapped[str | None] = mapped_column(String(100))
    ownership_history: Mapped[list | None] = mapped_column(JSONB)
    # List of {owner_id, acquired_date, transfer_type}

    # Verification Status
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verification_method: Mapped[str | None] = mapped_column(String(100))

    # Condition & Service History
    condition_notes: Mapped[str | None] = mapped_column(Text)
    service_history: Mapped[list | None] = mapped_column(JSONB)

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    variant: Mapped["ProductVariant"] = relationship(
        "ProductVariant",
        back_populates="authenticity_records",
    )

    def __repr__(self) -> str:
        return f"<ProductAuthenticity(id={self.id}, serial={self.serial_number})>"
