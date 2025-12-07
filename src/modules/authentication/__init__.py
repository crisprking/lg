"""
Authentication module for the Atelier Intelligence platform.

Provides:
- User authentication (JWT-based)
- Blockchain product authentication (NFT/Digital Passport)
- API key management for brand integrations
"""

from src.modules.authentication.auth_service import AuthService
from src.modules.authentication.blockchain_service import BlockchainAuthenticator
from src.modules.authentication.jwt_handler import JWTHandler

__all__ = [
    "AuthService",
    "BlockchainAuthenticator",
    "JWTHandler",
]
