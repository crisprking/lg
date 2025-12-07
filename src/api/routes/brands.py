"""
Brand management API endpoints.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.models.brand import Brand, BrandCategory, BrandTier

router = APIRouter()


class BrandResponse(BaseModel):
    """Brand response schema."""

    id: str
    name: str
    slug: str
    category: str
    tier: str
    description: str | None
    heritage_story: str | None
    logo_url: str | None
    website_url: str | None
    is_active: bool


class BrandListResponse(BaseModel):
    """Paginated brand list response."""

    items: list[BrandResponse]
    total: int
    page: int
    page_size: int
    pages: int


@router.get("", response_model=BrandListResponse)
async def list_brands(
    session: Annotated[AsyncSession, Depends(get_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    category: BrandCategory | None = None,
    tier: BrandTier | None = None,
    search: str | None = None,
) -> dict:
    """
    List all brands with optional filtering.

    - **category**: Filter by brand category
    - **tier**: Filter by subscription tier
    - **search**: Search by name
    """
    query = select(Brand).where(Brand.is_active == True)

    if category:
        query = query.where(Brand.category == category)
    if tier:
        query = query.where(Brand.tier == tier)
    if search:
        query = query.where(Brand.name.ilike(f"%{search}%"))

    # Get total count
    count_query = select(Brand).where(Brand.is_active == True)
    result = await session.execute(count_query)
    total = len(result.scalars().all())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(Brand.name)

    result = await session.execute(query)
    brands = result.scalars().all()

    return {
        "items": [
            BrandResponse(
                id=b.id,
                name=b.name,
                slug=b.slug,
                category=b.category.value,
                tier=b.tier.value,
                description=b.description,
                heritage_story=b.heritage_story,
                logo_url=b.logo_url,
                website_url=b.website_url,
                is_active=b.is_active,
            )
            for b in brands
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


@router.get("/{brand_id}", response_model=BrandResponse)
async def get_brand(
    brand_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """
    Get a specific brand by ID.
    """
    result = await session.execute(
        select(Brand).where(Brand.id == brand_id)
    )
    brand = result.scalar_one_or_none()

    if not brand:
        from src.core.exceptions import NotFoundError
        raise NotFoundError("Brand not found")

    return BrandResponse(
        id=brand.id,
        name=brand.name,
        slug=brand.slug,
        category=brand.category.value,
        tier=brand.tier.value,
        description=brand.description,
        heritage_story=brand.heritage_story,
        logo_url=brand.logo_url,
        website_url=brand.website_url,
        is_active=brand.is_active,
    )
