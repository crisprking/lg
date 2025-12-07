"""
Product catalog API endpoints.
"""

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.models.product import Product, ProductCategory, ProductStatus

router = APIRouter()


class ProductResponse(BaseModel):
    """Product response schema."""

    id: str
    name: str
    slug: str
    sku_prefix: str
    description: str | None
    brand_id: str
    category: str
    collection: str | None
    line: str | None
    base_price: float
    currency: str
    status: str
    is_limited_edition: bool
    is_customizable: bool
    primary_image_url: str | None
    tags: list[str] | None


class ProductDetailResponse(ProductResponse):
    """Detailed product response with variants."""

    short_description: str | None
    materials_description: str | None
    craftsmanship_hours: int | None
    dimensions: dict | None
    care_instructions: str | None
    gallery_urls: list[str] | None
    specifications: dict | None


class ProductListResponse(BaseModel):
    """Paginated product list response."""

    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
    pages: int


@router.get("", response_model=ProductListResponse)
async def list_products(
    session: Annotated[AsyncSession, Depends(get_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    brand_id: str | None = None,
    category: ProductCategory | None = None,
    status: ProductStatus | None = None,
    collection: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    search: str | None = None,
) -> dict:
    """
    List products with optional filtering.

    - **brand_id**: Filter by brand
    - **category**: Filter by category
    - **status**: Filter by status (active, limited, etc.)
    - **collection**: Filter by collection name
    - **min_price/max_price**: Price range filter
    - **search**: Search by name or description
    """
    query = select(Product).where(
        Product.status.in_([ProductStatus.ACTIVE, ProductStatus.WAITLIST_ONLY])
    )

    if brand_id:
        query = query.where(Product.brand_id == brand_id)
    if category:
        query = query.where(Product.category == category)
    if status:
        query = query.where(Product.status == status)
    if collection:
        query = query.where(Product.collection.ilike(f"%{collection}%"))
    if min_price:
        query = query.where(Product.base_price >= Decimal(str(min_price)))
    if max_price:
        query = query.where(Product.base_price <= Decimal(str(max_price)))
    if search:
        query = query.where(
            Product.name.ilike(f"%{search}%") |
            Product.description.ilike(f"%{search}%")
        )

    # Get total
    count_result = await session.execute(query)
    total = len(count_result.scalars().all())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(Product.is_featured.desc(), Product.name)

    result = await session.execute(query)
    products = result.scalars().all()

    return {
        "items": [
            ProductResponse(
                id=p.id,
                name=p.name,
                slug=p.slug,
                sku_prefix=p.sku_prefix,
                description=p.description,
                brand_id=p.brand_id,
                category=p.category.value,
                collection=p.collection,
                line=p.line,
                base_price=float(p.base_price),
                currency=p.currency,
                status=p.status.value,
                is_limited_edition=p.is_limited_edition,
                is_customizable=p.is_customizable,
                primary_image_url=p.primary_image_url,
                tags=p.tags,
            )
            for p in products
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


@router.get("/{product_id}", response_model=ProductDetailResponse)
async def get_product(
    product_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """
    Get detailed product information.
    """
    result = await session.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()

    if not product:
        from src.core.exceptions import NotFoundError
        raise NotFoundError("Product not found")

    return ProductDetailResponse(
        id=product.id,
        name=product.name,
        slug=product.slug,
        sku_prefix=product.sku_prefix,
        description=product.description,
        short_description=product.short_description,
        brand_id=product.brand_id,
        category=product.category.value,
        collection=product.collection,
        line=product.line,
        base_price=float(product.base_price),
        currency=product.currency,
        status=product.status.value,
        is_limited_edition=product.is_limited_edition,
        is_customizable=product.is_customizable,
        primary_image_url=product.primary_image_url,
        tags=product.tags,
        materials_description=product.materials_description,
        craftsmanship_hours=product.craftsmanship_hours,
        dimensions=product.dimensions,
        care_instructions=product.care_instructions,
        gallery_urls=product.gallery_urls,
        specifications=product.specifications,
    )
