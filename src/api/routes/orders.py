"""
Order management API endpoints.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.models.order import FulfillmentType, Order, OrderStatus
from src.modules.commerce import OrderService

router = APIRouter()


class OrderItemRequest(BaseModel):
    """Order item in request."""

    variant_id: str
    quantity: int = 1
    customization: dict | None = None


class AddressRequest(BaseModel):
    """Address schema."""

    name: str
    line1: str
    line2: str | None = None
    city: str
    state: str | None = None
    postal_code: str
    country: str
    phone: str | None = None


class CreateOrderRequest(BaseModel):
    """Create order request schema."""

    brand_id: str
    items: list[OrderItemRequest]
    billing_address: AddressRequest
    shipping_address: AddressRequest | None = None
    fulfillment_type: FulfillmentType = FulfillmentType.STANDARD_SHIPPING
    is_gift: bool = False
    gift_message: str | None = None
    gift_wrapping: str | None = None
    special_instructions: str | None = None


class OrderItemResponse(BaseModel):
    """Order item response schema."""

    id: str
    product_name: str
    variant_name: str
    sku: str
    quantity: int
    unit_price: float
    total_price: float
    is_customized: bool


class OrderResponse(BaseModel):
    """Order response schema."""

    id: str
    order_number: str
    brand_id: str
    client_id: str
    status: str
    payment_status: str
    subtotal: float
    shipping_amount: float
    tax_amount: float
    total_amount: float
    currency: str
    fulfillment_type: str
    is_gift: bool
    items: list[OrderItemResponse]


class OrderListResponse(BaseModel):
    """Paginated order list response."""

    items: list[OrderResponse]
    total: int
    page: int
    page_size: int
    pages: int


@router.get("", response_model=OrderListResponse)
async def list_orders(
    session: Annotated[AsyncSession, Depends(get_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    brand_id: str | None = None,
    client_id: str | None = None,
    status: OrderStatus | None = None,
) -> dict:
    """
    List orders with optional filtering.

    - **brand_id**: Filter by brand
    - **client_id**: Filter by client
    - **status**: Filter by order status
    """
    query = select(Order)

    if brand_id:
        query = query.where(Order.brand_id == brand_id)
    if client_id:
        query = query.where(Order.client_id == client_id)
    if status:
        query = query.where(Order.status == status)

    # Get total
    count_result = await session.execute(query)
    total = len(count_result.scalars().all())

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(Order.created_at.desc())

    result = await session.execute(query)
    orders = result.scalars().all()

    return {
        "items": [
            OrderResponse(
                id=o.id,
                order_number=o.order_number,
                brand_id=o.brand_id,
                client_id=o.client_id,
                status=o.status.value,
                payment_status=o.payment_status.value,
                subtotal=float(o.subtotal),
                shipping_amount=float(o.shipping_amount),
                tax_amount=float(o.tax_amount),
                total_amount=float(o.total_amount),
                currency=o.currency,
                fulfillment_type=o.fulfillment_type.value,
                is_gift=o.is_gift,
                items=[
                    OrderItemResponse(
                        id=item.id,
                        product_name=item.product_name,
                        variant_name=item.variant_name,
                        sku=item.sku,
                        quantity=item.quantity,
                        unit_price=float(item.unit_price),
                        total_price=float(item.total_price),
                        is_customized=item.is_customized,
                    )
                    for item in o.items
                ],
            )
            for o in orders
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


@router.post("", status_code=201, response_model=OrderResponse)
async def create_order(
    request: CreateOrderRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    # In production: current_user from auth dependency
) -> dict:
    """
    Create a new order.

    Initiates the order creation process with inventory validation
    and payment intent creation.
    """
    order_service = OrderService(session)

    # Convert request to service format
    items = [
        {
            "variant_id": item.variant_id,
            "quantity": item.quantity,
            "customization": item.customization,
        }
        for item in request.items
    ]

    billing_address = {
        "name": request.billing_address.name,
        "line1": request.billing_address.line1,
        "line2": request.billing_address.line2,
        "city": request.billing_address.city,
        "state": request.billing_address.state,
        "postal_code": request.billing_address.postal_code,
        "country": request.billing_address.country,
        "phone": request.billing_address.phone,
    }

    shipping_address = None
    if request.shipping_address:
        shipping_address = {
            "name": request.shipping_address.name,
            "line1": request.shipping_address.line1,
            "line2": request.shipping_address.line2,
            "city": request.shipping_address.city,
            "state": request.shipping_address.state,
            "postal_code": request.shipping_address.postal_code,
            "country": request.shipping_address.country,
            "phone": request.shipping_address.phone,
        }

    # Create order (client_id would come from auth in production)
    order = await order_service.create_order(
        client_id="placeholder_client_id",  # From auth in production
        brand_id=request.brand_id,
        items=items,
        billing_address=billing_address,
        shipping_address=shipping_address,
        fulfillment_type=request.fulfillment_type,
        is_gift=request.is_gift,
        gift_message=request.gift_message,
        gift_wrapping=request.gift_wrapping,
        special_instructions=request.special_instructions,
    )

    return OrderResponse(
        id=order.id,
        order_number=order.order_number,
        brand_id=order.brand_id,
        client_id=order.client_id,
        status=order.status.value,
        payment_status=order.payment_status.value,
        subtotal=float(order.subtotal),
        shipping_amount=float(order.shipping_amount),
        tax_amount=float(order.tax_amount),
        total_amount=float(order.total_amount),
        currency=order.currency,
        fulfillment_type=order.fulfillment_type.value,
        is_gift=order.is_gift,
        items=[
            OrderItemResponse(
                id=item.id,
                product_name=item.product_name,
                variant_name=item.variant_name,
                sku=item.sku,
                quantity=item.quantity,
                unit_price=float(item.unit_price),
                total_price=float(item.total_price),
                is_customized=item.is_customized,
            )
            for item in order.items
        ],
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """
    Get order details by ID.
    """
    order_service = OrderService(session)
    order = await order_service.get_order(order_id)

    if not order:
        from src.core.exceptions import NotFoundError
        raise NotFoundError("Order not found")

    return OrderResponse(
        id=order.id,
        order_number=order.order_number,
        brand_id=order.brand_id,
        client_id=order.client_id,
        status=order.status.value,
        payment_status=order.payment_status.value,
        subtotal=float(order.subtotal),
        shipping_amount=float(order.shipping_amount),
        tax_amount=float(order.tax_amount),
        total_amount=float(order.total_amount),
        currency=order.currency,
        fulfillment_type=order.fulfillment_type.value,
        is_gift=order.is_gift,
        items=[
            OrderItemResponse(
                id=item.id,
                product_name=item.product_name,
                variant_name=item.variant_name,
                sku=item.sku,
                quantity=item.quantity,
                unit_price=float(item.unit_price),
                total_price=float(item.total_price),
                is_customized=item.is_customized,
            )
            for item in order.items
        ],
    )
