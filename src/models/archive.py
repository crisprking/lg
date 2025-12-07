"""
Heritage Archive models for luxury brand history preservation.

Supports:
- Historical collection cataloging
- Design DNA preservation
- Trend analysis from archives
- Virtual museum exhibitions
"""

from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditableModel


class ArchiveItemType(str, Enum):
    """Type of archived item."""

    PRODUCT = "product"  # Physical product
    SKETCH = "sketch"  # Design sketch
    PATTERN = "pattern"  # Production pattern
    PHOTOGRAPH = "photograph"
    DOCUMENT = "document"  # Letters, catalogs, etc.
    FABRIC_SWATCH = "fabric_swatch"
    ADVERTISEMENT = "advertisement"
    RUNWAY_LOOK = "runway_look"
    CELEBRITY_MOMENT = "celebrity_moment"
    PRESS_CLIPPING = "press_clipping"
    VIDEO = "video"
    AUDIO = "audio"
    OTHER = "other"


class ArchiveItemCondition(str, Enum):
    """Physical condition of archived item."""

    EXCELLENT = "excellent"
    VERY_GOOD = "very_good"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    FRAGILE = "fragile"
    REQUIRES_RESTORATION = "requires_restoration"


class ArchiveCollection(AuditableModel):
    """
    Collection of archived items grouped by theme, era, or designer.
    """

    __tablename__ = "archive_collections"

    # Basic Information
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)

    # Brand Association
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id"), nullable=False, index=True)

    # Collection Details
    collection_type: Mapped[str | None] = mapped_column(String(100))
    # e.g., "designer_retrospective", "decade", "theme", "technique"

    era: Mapped[str | None] = mapped_column(String(100))  # e.g., "1950s", "Art Deco"
    start_year: Mapped[int | None] = mapped_column(Integer)
    end_year: Mapped[int | None] = mapped_column(Integer)

    # Designer Association
    designer_name: Mapped[str | None] = mapped_column(String(255))
    designer_tenure_start: Mapped[int | None] = mapped_column(Integer)
    designer_tenure_end: Mapped[int | None] = mapped_column(Integer)

    # Curation
    curator_notes: Mapped[str | None] = mapped_column(Text)
    significance: Mapped[str | None] = mapped_column(Text)
    exhibition_history: Mapped[list | None] = mapped_column(JSONB)

    # Display Settings
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    cover_image_url: Mapped[str | None] = mapped_column(String(500))
    gallery_urls: Mapped[list[str] | None] = mapped_column(ARRAY(String(500)))

    # Virtual Exhibition
    virtual_tour_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    virtual_tour_url: Mapped[str | None] = mapped_column(String(500))

    # Statistics
    item_count: Mapped[int] = mapped_column(Integer, default=0)
    view_count: Mapped[int] = mapped_column(Integer, default=0)

    # Metadata
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    items: Mapped[list["ArchiveItem"]] = relationship("ArchiveItem", back_populates="collection")

    def __repr__(self) -> str:
        return f"<ArchiveCollection(id={self.id}, name={self.name})>"


class ArchiveItem(AuditableModel):
    """
    Individual item in the heritage archive.

    Can be physical products, sketches, photographs,
    documents, or any other historically significant item.
    """

    __tablename__ = "archive_items"

    # Basic Information
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    item_type: Mapped[ArchiveItemType] = mapped_column(
        SQLEnum(ArchiveItemType),
        default=ArchiveItemType.OTHER,
    )

    # Collection Association
    collection_id: Mapped[str | None] = mapped_column(
        ForeignKey("archive_collections.id"),
        index=True,
    )
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id"), nullable=False, index=True)

    # Identification
    archive_number: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    accession_number: Mapped[str | None] = mapped_column(String(100))
    original_sku: Mapped[str | None] = mapped_column(String(100))

    # Dating
    creation_date: Mapped[date | None] = mapped_column(Date)
    creation_date_circa: Mapped[bool] = mapped_column(Boolean, default=False)
    creation_year: Mapped[int | None] = mapped_column(Integer)
    season_collection: Mapped[str | None] = mapped_column(String(100))
    # e.g., "Spring/Summer 1954"

    # Creator/Designer
    designer_name: Mapped[str | None] = mapped_column(String(255))
    artisan_name: Mapped[str | None] = mapped_column(String(255))
    atelier_origin: Mapped[str | None] = mapped_column(String(255))

    # Physical Description
    materials: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    techniques: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    colors: Mapped[list[str] | None] = mapped_column(ARRAY(String(50)))
    dimensions: Mapped[dict | None] = mapped_column(JSONB)
    weight_grams: Mapped[int | None] = mapped_column(Integer)

    # Condition (for physical items)
    condition: Mapped[ArchiveItemCondition | None] = mapped_column(
        SQLEnum(ArchiveItemCondition),
    )
    condition_notes: Mapped[str | None] = mapped_column(Text)
    last_condition_assessment: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Provenance
    provenance: Mapped[str | None] = mapped_column(Text)
    previous_owners: Mapped[list | None] = mapped_column(JSONB)
    acquisition_date: Mapped[date | None] = mapped_column(Date)
    acquisition_method: Mapped[str | None] = mapped_column(String(100))
    # e.g., "purchase", "donation", "internal_transfer"

    # Storage
    storage_location: Mapped[str | None] = mapped_column(String(255))
    storage_conditions: Mapped[dict | None] = mapped_column(JSONB)
    # e.g., {temperature: 20, humidity: 50, light_exposure: "minimal"}

    # Digital Assets
    primary_image_url: Mapped[str | None] = mapped_column(String(500))
    image_urls: Mapped[list[str] | None] = mapped_column(ARRAY(String(500)))
    high_res_available: Mapped[bool] = mapped_column(Boolean, default=False)
    video_url: Mapped[str | None] = mapped_column(String(500))
    _3d_model_url: Mapped[str | None] = mapped_column(String(500))

    # AI-Generated Content
    ai_description: Mapped[str | None] = mapped_column(Text)
    ai_style_analysis: Mapped[dict | None] = mapped_column(JSONB)
    ai_embedding_vector: Mapped[list | None] = mapped_column(JSONB)
    similar_items: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))

    # Design DNA
    design_elements: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    # e.g., ["saddle_stitch", "bamboo_handle", "horsebit"]

    style_influences: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    influenced_by: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))  # Archive IDs

    # References
    related_products: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    bibliography: Mapped[list | None] = mapped_column(JSONB)
    exhibition_history: Mapped[list | None] = mapped_column(JSONB)

    # Publication & Access
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    access_level: Mapped[str] = mapped_column(String(50), default="internal")
    # "public", "internal", "restricted", "curator_only"

    # Research Notes
    curator_notes: Mapped[str | None] = mapped_column(Text)
    research_notes: Mapped[str | None] = mapped_column(Text)

    # Statistics
    view_count: Mapped[int] = mapped_column(Integer, default=0)

    # Metadata
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    collection: Mapped["ArchiveCollection"] = relationship(
        "ArchiveCollection",
        back_populates="items",
    )

    def __repr__(self) -> str:
        return f"<ArchiveItem(id={self.id}, title={self.title[:30]}...)>"


class ArchiveDesignElement(AuditableModel):
    """
    Catalog of signature design elements / DNA.

    Used for pattern recognition and design continuity analysis.
    """

    __tablename__ = "archive_design_elements"

    # Identification
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id"), nullable=False, index=True)

    # Classification
    category: Mapped[str | None] = mapped_column(String(100))
    # e.g., "hardware", "stitch", "pattern", "closure", "shape"

    description: Mapped[str | None] = mapped_column(Text)
    origin_story: Mapped[str | None] = mapped_column(Text)

    # Visual Reference
    image_url: Mapped[str | None] = mapped_column(String(500))
    diagram_url: Mapped[str | None] = mapped_column(String(500))
    technical_drawing_url: Mapped[str | None] = mapped_column(String(500))

    # History
    first_introduced: Mapped[int | None] = mapped_column(Integer)  # Year
    introduced_by: Mapped[str | None] = mapped_column(String(255))  # Designer name
    status: Mapped[str] = mapped_column(String(50), default="active")
    # "active", "discontinued", "vintage_only"

    # AI Recognition
    ai_recognition_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    ai_recognition_model: Mapped[str | None] = mapped_column(String(255))
    ai_signature_vector: Mapped[list | None] = mapped_column(JSONB)

    # Usage Statistics
    current_product_count: Mapped[int] = mapped_column(Integer, default=0)
    archive_item_count: Mapped[int] = mapped_column(Integer, default=0)

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    def __repr__(self) -> str:
        return f"<ArchiveDesignElement(id={self.id}, name={self.name})>"
