"""
User models for platform access and administration.

Supports:
- Brand staff (boutique, HQ, marketing)
- Platform administrators
- Personal shoppers / client advisors
"""

from datetime import datetime
from enum import Enum

from sqlalchemy import Boolean, DateTime, Enum as SQLEnum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditableModel


class UserRole(str, Enum):
    """User role within the platform."""

    # Platform Roles
    SUPER_ADMIN = "super_admin"  # Full platform access
    PLATFORM_ADMIN = "platform_admin"  # Platform management
    PLATFORM_SUPPORT = "platform_support"  # Customer support

    # Brand Roles
    BRAND_ADMIN = "brand_admin"  # Full brand access
    BRAND_MANAGER = "brand_manager"  # Brand management
    BOUTIQUE_MANAGER = "boutique_manager"  # Boutique management

    # Client-Facing Roles
    CLIENT_ADVISOR = "client_advisor"  # Personal shopper / SA
    BOUTIQUE_STAFF = "boutique_staff"  # General boutique staff

    # Specialized Roles
    INVENTORY_MANAGER = "inventory_manager"
    MARKETING_MANAGER = "marketing_manager"
    FINANCE_MANAGER = "finance_manager"
    ARCHIVE_CURATOR = "archive_curator"

    # Read-Only
    VIEWER = "viewer"


class UserStatus(str, Enum):
    """User account status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    SUSPENDED = "suspended"
    LOCKED = "locked"


class User(AuditableModel):
    """
    Platform user (staff, not end clients).

    Represents brand employees, platform admins,
    and other staff with platform access.
    """

    __tablename__ = "users"

    # Basic Information
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(50))

    # Authentication
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mfa_secret: Mapped[str | None] = mapped_column(String(255))
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    login_count: Mapped[int] = mapped_column(default=0)
    failed_login_count: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Status & Role
    status: Mapped[UserStatus] = mapped_column(
        SQLEnum(UserStatus),
        default=UserStatus.PENDING,
    )
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole),
        default=UserRole.VIEWER,
    )
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)

    # Brand Association
    brand_id: Mapped[str | None] = mapped_column(ForeignKey("brands.id"), index=True)
    boutique_ids: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))

    # Profile
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    job_title: Mapped[str | None] = mapped_column(String(255))
    department: Mapped[str | None] = mapped_column(String(100))
    bio: Mapped[str | None] = mapped_column(Text)

    # For Client Advisors
    specializations: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    # e.g., ["leather_goods", "jewelry", "VIP_clients"]
    languages_spoken: Mapped[list[str] | None] = mapped_column(ARRAY(String(50)))
    max_clients: Mapped[int | None] = mapped_column()  # Client capacity

    # Preferences
    language_preference: Mapped[str] = mapped_column(String(10), default="en")
    timezone: Mapped[str] = mapped_column(String(50), default="UTC")
    notification_preferences: Mapped[dict | None] = mapped_column(JSONB)

    # Permissions (granular permissions beyond role)
    custom_permissions: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))
    restricted_permissions: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)))

    # Session Management
    refresh_token_hash: Mapped[str | None] = mapped_column(String(255))
    token_version: Mapped[int] = mapped_column(default=1)

    # Audit
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invited_by: Mapped[str | None] = mapped_column(String(100))
    invitation_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    # Relationships
    brand: Mapped["Brand"] = relationship("Brand", back_populates="users")

    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}"

    def has_permission(self, permission: str) -> bool:
        """Check if user has a specific permission."""
        # Super admin has all permissions
        if self.is_superuser:
            return True

        # Check if explicitly restricted
        if self.restricted_permissions and permission in self.restricted_permissions:
            return False

        # Check custom permissions
        if self.custom_permissions and permission in self.custom_permissions:
            return True

        # Role-based permissions would be checked here
        return False

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"


class UserSession(AuditableModel):
    """
    Track user sessions for security and analytics.
    """

    __tablename__ = "user_sessions"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    # Session Details
    session_token_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Device Information
    user_agent: Mapped[str | None] = mapped_column(String(500))
    ip_address: Mapped[str | None] = mapped_column(String(50))
    device_type: Mapped[str | None] = mapped_column(String(50))
    device_name: Mapped[str | None] = mapped_column(String(255))

    # Location
    country: Mapped[str | None] = mapped_column(String(100))
    city: Mapped[str | None] = mapped_column(String(100))

    # Activity
    last_activity: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Termination
    terminated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    termination_reason: Mapped[str | None] = mapped_column(String(100))

    def __repr__(self) -> str:
        return f"<UserSession(id={self.id}, user_id={self.user_id})>"


class AuditLog(AuditableModel):
    """
    Comprehensive audit log for security and compliance.
    """

    __tablename__ = "audit_logs"

    # Actor
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True)
    user_email: Mapped[str | None] = mapped_column(String(255))
    user_role: Mapped[str | None] = mapped_column(String(50))

    # Action
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # e.g., "user.login", "order.create", "product.update"

    resource_type: Mapped[str | None] = mapped_column(String(100))
    resource_id: Mapped[str | None] = mapped_column(String(100))

    # Details
    description: Mapped[str | None] = mapped_column(Text)
    changes: Mapped[dict | None] = mapped_column(JSONB)
    # {field: {old: ..., new: ...}}

    # Context
    ip_address: Mapped[str | None] = mapped_column(String(50))
    user_agent: Mapped[str | None] = mapped_column(String(500))
    request_id: Mapped[str | None] = mapped_column(String(100))

    # Outcome
    status: Mapped[str] = mapped_column(String(50), default="success")
    # "success", "failure", "error"
    error_message: Mapped[str | None] = mapped_column(Text)

    # Brand Context
    brand_id: Mapped[str | None] = mapped_column(String(100))

    # Metadata
    metadata: Mapped[dict | None] = mapped_column(JSONB, default=dict)

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, action={self.action})>"
