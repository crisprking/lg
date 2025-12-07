"""
Client management API endpoints.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.models.client import Client, ClientStatus, ClientTier

router = APIRouter()


class ClientResponse(BaseModel):
    """Client response schema."""

    id: str
    first_name: str
    last_name: str
    email: str
    phone: str | None
    status: str
    tier: str
    city: str | None
    country: str | None
    lifetime_value: float
    total_orders: int


class ClientDetailResponse(ClientResponse):
    """Detailed client response."""

    date_of_birth: str | None
    language_preference: str
    style_archetype: str | None
    preferred_colors: list[str] | None
    preferred_brands: list[str] | None
    internal_notes: str | None


class ClientListResponse(BaseModel):
    """Paginated client list response."""

    items: list[ClientResponse]
    total: int
    page: int
    page_size: int
    pages: int


class CreateClientRequest(BaseModel):
    """Create client request schema."""

    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None = None
    city: str | None = None
    country: str | None = None
    language_preference: str = "en"


@router.get("", response_model=ClientListResponse)
async def list_clients(
    session: Annotated[AsyncSession, Depends(get_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    tier: ClientTier | None = None,
    status: ClientStatus | None = None,
    search: str | None = None,
) -> dict:
    """
    List clients with optional filtering.

    - **tier**: Filter by client tier (standard, gold, platinum, etc.)
    - **status**: Filter by status
    - **search**: Search by name or email
    """
    query = select(Client)

    if tier:
        query = query.where(Client.tier == tier)
    if status:
        query = query.where(Client.status == status)
    if search:
        query = query.where(
            Client.first_name.ilike(f"%{search}%") |
            Client.last_name.ilike(f"%{search}%") |
            Client.email.ilike(f"%{search}%")
        )

    # Get total
    count_result = await session.execute(query)
    total = len(count_result.scalars().all())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(Client.lifetime_value.desc())

    result = await session.execute(query)
    clients = result.scalars().all()

    return {
        "items": [
            ClientResponse(
                id=c.id,
                first_name=c.first_name,
                last_name=c.last_name,
                email=c.email,
                phone=c.phone,
                status=c.status.value,
                tier=c.tier.value,
                city=c.city,
                country=c.country,
                lifetime_value=float(c.lifetime_value),
                total_orders=c.total_orders,
            )
            for c in clients
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


@router.get("/{client_id}", response_model=ClientDetailResponse)
async def get_client(
    client_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """
    Get detailed client information.
    """
    result = await session.execute(
        select(Client).where(Client.id == client_id)
    )
    client = result.scalar_one_or_none()

    if not client:
        from src.core.exceptions import NotFoundError
        raise NotFoundError("Client not found")

    # Get profile data
    profile = client.profile if hasattr(client, "profile") else None

    return ClientDetailResponse(
        id=client.id,
        first_name=client.first_name,
        last_name=client.last_name,
        email=client.email,
        phone=client.phone,
        status=client.status.value,
        tier=client.tier.value,
        city=client.city,
        country=client.country,
        lifetime_value=float(client.lifetime_value),
        total_orders=client.total_orders,
        date_of_birth=str(client.date_of_birth) if client.date_of_birth else None,
        language_preference=client.language_preference,
        style_archetype=profile.style_archetype if profile else None,
        preferred_colors=profile.preferred_colors if profile else None,
        preferred_brands=client.preferred_brands,
        internal_notes=client.internal_notes,
    )


@router.post("", status_code=201, response_model=ClientResponse)
async def create_client(
    request: CreateClientRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """
    Create a new client record.
    """
    client = Client(
        first_name=request.first_name,
        last_name=request.last_name,
        email=request.email.lower(),
        phone=request.phone,
        city=request.city,
        country=request.country,
        language_preference=request.language_preference,
        status=ClientStatus.ACTIVE,
        tier=ClientTier.STANDARD,
    )

    session.add(client)
    await session.flush()

    return ClientResponse(
        id=client.id,
        first_name=client.first_name,
        last_name=client.last_name,
        email=client.email,
        phone=client.phone,
        status=client.status.value,
        tier=client.tier.value,
        city=client.city,
        country=client.country,
        lifetime_value=0.0,
        total_orders=0,
    )
