"""
Authentication service for user management.

Handles user registration, login, password management,
and session handling for the luxury fashion platform.
"""

from datetime import datetime, timezone
from typing import Any

from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import AuthenticationError, ConflictError, NotFoundError
from src.core.logging import get_logger
from src.models.user import User, UserSession, UserStatus
from src.modules.authentication.jwt_handler import JWTHandler, TokenPair

logger = get_logger(__name__)

# Password hashing configuration
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,
)


class AuthService:
    """
    Service for user authentication and session management.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.jwt_handler = JWTHandler()

    async def register_user(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        role: str = "viewer",
        brand_id: str | None = None,
        invited_by: str | None = None,
    ) -> User:
        """
        Register a new user account.

        Args:
            email: User's email address
            password: Plain text password (will be hashed)
            first_name: User's first name
            last_name: User's last name
            role: Initial role assignment
            brand_id: Associated brand ID
            invited_by: ID of user who sent invitation

        Returns:
            Created User instance

        Raises:
            ConflictError: If email already exists
        """
        # Check for existing user
        existing = await self._get_user_by_email(email)
        if existing:
            logger.warning("registration_email_exists", email=email)
            raise ConflictError("A user with this email already exists")

        # Hash password
        password_hash = self._hash_password(password)

        # Create user
        user = User(
            email=email.lower().strip(),
            password_hash=password_hash,
            first_name=first_name,
            last_name=last_name,
            role=role,
            brand_id=brand_id,
            status=UserStatus.PENDING,
            invited_by=invited_by,
        )

        self.session.add(user)
        await self.session.flush()

        logger.info("user_registered", user_id=user.id, email=email, role=role)

        return user

    async def login(
        self,
        email: str,
        password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[User, TokenPair]:
        """
        Authenticate user and create session.

        Args:
            email: User's email address
            password: Plain text password
            ip_address: Client IP address for logging
            user_agent: Client user agent string

        Returns:
            Tuple of (User, TokenPair)

        Raises:
            AuthenticationError: If credentials are invalid
        """
        # Find user
        user = await self._get_user_by_email(email)
        if not user:
            logger.warning("login_failed_user_not_found", email=email)
            raise AuthenticationError("Invalid email or password")

        # Check account status
        if user.status == UserStatus.SUSPENDED:
            logger.warning("login_failed_suspended", user_id=user.id)
            raise AuthenticationError("Account is suspended")

        if user.status == UserStatus.LOCKED:
            if user.locked_until and user.locked_until > datetime.now(timezone.utc):
                logger.warning("login_failed_locked", user_id=user.id)
                raise AuthenticationError("Account is temporarily locked")
            # Unlock if lock period has passed
            user.status = UserStatus.ACTIVE
            user.failed_login_count = 0

        # Verify password
        if not self._verify_password(password, user.password_hash):
            await self._handle_failed_login(user)
            raise AuthenticationError("Invalid email or password")

        # Reset failed attempts on successful login
        user.failed_login_count = 0
        user.last_login = datetime.now(timezone.utc)
        user.login_count += 1

        # Activate pending users on first login
        if user.status == UserStatus.PENDING:
            user.status = UserStatus.ACTIVE
            user.invitation_accepted_at = datetime.now(timezone.utc)

        # Create tokens
        tokens = self.jwt_handler.create_token_pair(
            user_id=user.id,
            email=user.email,
            role=user.role.value,
            brand_id=user.brand_id,
            token_version=user.token_version,
        )

        # Create session record
        await self._create_session(
            user_id=user.id,
            refresh_token=tokens.refresh_token,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        await self.session.flush()

        logger.info(
            "user_logged_in",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
        )

        return user, tokens

    async def refresh_tokens(
        self,
        refresh_token: str,
    ) -> tuple[User, TokenPair]:
        """
        Refresh access token using refresh token.

        Args:
            refresh_token: Valid refresh token

        Returns:
            Tuple of (User, new TokenPair)

        Raises:
            AuthenticationError: If refresh token is invalid
        """
        # Verify refresh token
        payload = self.jwt_handler.verify_token(refresh_token, token_type="refresh")

        # Get user
        user = await self._get_user_by_id(payload.sub)
        if not user:
            raise AuthenticationError("User not found")

        # Verify token version (for forced logout)
        if payload.version != user.token_version:
            logger.warning("refresh_failed_version_mismatch", user_id=user.id)
            raise AuthenticationError("Token has been revoked")

        # Create new token pair
        tokens = self.jwt_handler.create_token_pair(
            user_id=user.id,
            email=user.email,
            role=user.role.value,
            brand_id=user.brand_id,
            token_version=user.token_version,
        )

        logger.debug("tokens_refreshed", user_id=user.id)

        return user, tokens

    async def logout(self, user_id: str, session_token: str | None = None) -> None:
        """
        Logout user and invalidate session.

        Args:
            user_id: User ID
            session_token: Specific session to invalidate (or all if None)
        """
        if session_token:
            # Invalidate specific session
            result = await self.session.execute(
                select(UserSession).where(
                    UserSession.user_id == user_id,
                    UserSession.is_active == True,
                )
            )
            sessions = result.scalars().all()
            for s in sessions:
                s.is_active = False
                s.terminated_at = datetime.now(timezone.utc)
                s.termination_reason = "logout"
        else:
            # Invalidate all sessions (logout everywhere)
            user = await self._get_user_by_id(user_id)
            if user:
                user.token_version += 1

        await self.session.flush()
        logger.info("user_logged_out", user_id=user_id)

    async def change_password(
        self,
        user_id: str,
        current_password: str,
        new_password: str,
    ) -> None:
        """
        Change user's password.

        Args:
            user_id: User ID
            current_password: Current password for verification
            new_password: New password to set

        Raises:
            AuthenticationError: If current password is wrong
        """
        user = await self._get_user_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        # Verify current password
        if not self._verify_password(current_password, user.password_hash):
            raise AuthenticationError("Current password is incorrect")

        # Update password
        user.password_hash = self._hash_password(new_password)
        user.password_changed_at = datetime.now(timezone.utc)
        user.token_version += 1  # Force re-login on all devices

        await self.session.flush()
        logger.info("password_changed", user_id=user_id)

    async def verify_access_token(self, token: str) -> User:
        """
        Verify access token and return user.

        Args:
            token: JWT access token

        Returns:
            User instance

        Raises:
            AuthenticationError: If token is invalid
        """
        payload = self.jwt_handler.verify_token(token, token_type="access")

        user = await self._get_user_by_id(payload.sub)
        if not user:
            raise AuthenticationError("User not found")

        if user.status in [UserStatus.SUSPENDED, UserStatus.LOCKED]:
            raise AuthenticationError("Account is not active")

        # Verify token version
        if payload.version != user.token_version:
            raise AuthenticationError("Token has been revoked")

        return user

    # Private helper methods

    async def _get_user_by_email(self, email: str) -> User | None:
        """Get user by email address."""
        result = await self.session.execute(
            select(User).where(User.email == email.lower().strip())
        )
        return result.scalar_one_or_none()

    async def _get_user_by_id(self, user_id: str) -> User | None:
        """Get user by ID."""
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def _handle_failed_login(self, user: User) -> None:
        """Handle failed login attempt."""
        user.failed_login_count += 1

        # Lock account after 5 failed attempts
        if user.failed_login_count >= 5:
            user.status = UserStatus.LOCKED
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=30)
            logger.warning("account_locked", user_id=user.id)

        await self.session.flush()

    async def _create_session(
        self,
        user_id: str,
        refresh_token: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> UserSession:
        """Create a new user session."""
        from hashlib import sha256

        session = UserSession(
            user_id=user_id,
            session_token_hash=sha256(refresh_token.encode()).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            ip_address=ip_address,
            user_agent=user_agent,
            last_activity=datetime.now(timezone.utc),
        )

        self.session.add(session)
        return session

    def _hash_password(self, password: str) -> str:
        """Hash a password using bcrypt."""
        return pwd_context.hash(password)

    def _verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return pwd_context.verify(plain_password, hashed_password)


# Import timedelta for the _handle_failed_login method
from datetime import timedelta
