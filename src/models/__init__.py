"""
Database models for the Atelier Intelligence platform.

Models are organized by domain:
- Brands & Organizations
- Products & Inventory
- Clients & Relationships
- Orders & Commerce
- Authentication & Security
- Heritage Archive
"""

from src.models.brand import Brand, BrandTier
from src.models.product import Product, ProductVariant, ProductAuthenticity
from src.models.client import Client, ClientProfile, ClientPreferences
from src.models.order import Order, OrderItem, OrderStatus
from src.models.user import User, UserRole
from src.models.archive import ArchiveItem, ArchiveCollection
from src.models.waitlist import WaitlistEntry

__all__ = [
    "Brand",
    "BrandTier",
    "Product",
    "ProductVariant",
    "ProductAuthenticity",
    "Client",
    "ClientProfile",
    "ClientPreferences",
    "Order",
    "OrderItem",
    "OrderStatus",
    "User",
    "UserRole",
    "ArchiveItem",
    "ArchiveCollection",
    "WaitlistEntry",
]
