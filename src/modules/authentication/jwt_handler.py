"""
JWT token handling for user authentication.

Provides secure token generation and validation
with support for access and refresh tokens.
"""

from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from pydantic import BaseModel

from src.core.config import settings
from src.core.exceptions import AuthenticationError
from src.core.logging import get_logger

logger = get_logger(__name__)


class TokenPayload(BaseModel):
    """JWT token payload structure."""

    sub: str  # Subject (user_id)
    email: str
    role: str
    brand_id: str | None = None
    exp: datetime
    iat: datetime
    type: str  # "access" or "refresh"
    jti: str | None = None  # JWT ID for token invalidation
    version: int = 1  # Token version for forced logout


class TokenPair(BaseModel):
    """Access and refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class JWTHandler:
    """
    Handles JWT token operations for authentication.
    """

    def __init__(
        self,
        secret_key: str | None = None,
        algorithm: str | None = None,
    ) -> None:
        self.secret_key = secret_key or settings.secret_key.get_secret_value()
        self.algorithm = algorithm or settings.jwt_algorithm
        self.access_token_expiry = timedelta(hours=settings.jwt_expiration_hours)
        self.refresh_token_expiry = timedelta(days=settings.jwt_refresh_expiration_days)

    def create_access_token(
        self,
        user_id: str,
        email: str,
        role: str,
        brand_id: str | None = None,
        additional_claims: dict[str, Any] | None = None,
        token_version: int = 1,
    ) -> str:
        """
        Create a new access token.

        Args:
            user_id: Unique user identifier
            email: User's email address
            role: User's role in the system
            brand_id: Associated brand ID (if applicable)
            additional_claims: Extra claims to include in token
            token_version: Version number for token invalidation

        Returns:
            Encoded JWT access token
        """
        now = datetime.now(timezone.utc)
        expire = now + self.access_token_expiry

        payload = {
            "sub": user_id,
            "email": email,
            "role": role,
            "brand_id": brand_id,
            "exp": expire,
            "iat": now,
            "type": "access",
            "version": token_version,
        }

        if additional_claims:
            payload.update(additional_claims)

        logger.debug("access_token_created", user_id=user_id, expires=expire.isoformat())

        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    def create_refresh_token(
        self,
        user_id: str,
        email: str,
        jti: str | None = None,
        token_version: int = 1,
    ) -> str:
        """
        Create a new refresh token.

        Args:
            user_id: Unique user identifier
            email: User's email address
            jti: Unique token identifier for revocation
            token_version: Version number for token invalidation

        Returns:
            Encoded JWT refresh token
        """
        now = datetime.now(timezone.utc)
        expire = now + self.refresh_token_expiry

        payload = {
            "sub": user_id,
            "email": email,
            "exp": expire,
            "iat": now,
            "type": "refresh",
            "jti": jti or self._generate_jti(),
            "version": token_version,
        }

        logger.debug("refresh_token_created", user_id=user_id, expires=expire.isoformat())

        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    def create_token_pair(
        self,
        user_id: str,
        email: str,
        role: str,
        brand_id: str | None = None,
        additional_claims: dict[str, Any] | None = None,
        token_version: int = 1,
    ) -> TokenPair:
        """
        Create both access and refresh tokens.

        Args:
            user_id: Unique user identifier
            email: User's email address
            role: User's role in the system
            brand_id: Associated brand ID
            additional_claims: Extra claims for access token
            token_version: Version for token invalidation

        Returns:
            TokenPair with both tokens
        """
        access_token = self.create_access_token(
            user_id=user_id,
            email=email,
            role=role,
            brand_id=brand_id,
            additional_claims=additional_claims,
            token_version=token_version,
        )

        refresh_token = self.create_refresh_token(
            user_id=user_id,
            email=email,
            token_version=token_version,
        )

        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=int(self.access_token_expiry.total_seconds()),
        )

    def verify_token(self, token: str, token_type: str = "access") -> TokenPayload:
        """
        Verify and decode a JWT token.

        Args:
            token: The JWT token to verify
            token_type: Expected token type ("access" or "refresh")

        Returns:
            Decoded token payload

        Raises:
            AuthenticationError: If token is invalid or expired
        """
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
            )

            # Verify token type
            if payload.get("type") != token_type:
                logger.warning(
                    "token_type_mismatch",
                    expected=token_type,
                    received=payload.get("type"),
                )
                raise AuthenticationError("Invalid token type")

            return TokenPayload(**payload)

        except JWTError as e:
            logger.warning("token_verification_failed", error=str(e))
            raise AuthenticationError("Invalid or expired token") from e

    def decode_token_unverified(self, token: str) -> dict[str, Any]:
        """
        Decode a token without verification (for debugging).

        Args:
            token: The JWT token to decode

        Returns:
            Decoded payload without verification

        Warning:
            Only use for debugging, never trust unverified tokens
        """
        return jwt.get_unverified_claims(token)

    def _generate_jti(self) -> str:
        """Generate a unique JWT ID."""
        import uuid

        return str(uuid.uuid4())

    def get_token_expiry(self, token: str) -> datetime | None:
        """
        Get the expiry time of a token.

        Args:
            token: The JWT token

        Returns:
            Expiry datetime or None if invalid
        """
        try:
            claims = self.decode_token_unverified(token)
            exp = claims.get("exp")
            if exp:
                return datetime.fromtimestamp(exp, tz=timezone.utc)
        except Exception:
            pass
        return None

    def is_token_expired(self, token: str) -> bool:
        """
        Check if a token is expired.

        Args:
            token: The JWT token to check

        Returns:
            True if expired, False otherwise
        """
        expiry = self.get_token_expiry(token)
        if expiry is None:
            return True
        return datetime.now(timezone.utc) > expiry
