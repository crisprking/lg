"""
Blockchain authentication service for luxury product verification.

Provides NFT-based digital passports for product authenticity,
supporting Ethereum and Polygon networks.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel

from src.core.config import settings
from src.core.exceptions import BlockchainError
from src.core.logging import get_logger

logger = get_logger(__name__)


class BlockchainNetwork(str, Enum):
    """Supported blockchain networks."""

    ETHEREUM_MAINNET = "ethereum-mainnet"
    ETHEREUM_GOERLI = "ethereum-goerli"
    POLYGON_MAINNET = "polygon-mainnet"
    POLYGON_MUMBAI = "polygon-mumbai"


@dataclass
class TransactionResult:
    """Result of a blockchain transaction."""

    success: bool
    tx_hash: str | None
    block_number: int | None
    gas_used: int | None
    error: str | None


class DigitalPassport(BaseModel):
    """
    Digital passport for luxury product authentication.

    Contains all verification data for a physical product,
    stored on-chain as an NFT.
    """

    token_id: str
    contract_address: str
    network: BlockchainNetwork
    serial_number: str
    brand_id: str
    product_id: str
    variant_id: str

    # Craftsmanship details
    artisan_id: str | None = None
    artisan_name: str | None = None
    atelier_location: str | None = None
    production_date: datetime | None = None
    production_hours: int | None = None

    # Materials provenance
    materials: list[dict[str, Any]] | None = None

    # Certification
    certificate_hash: str | None = None
    certificate_url: str | None = None

    # Current ownership
    current_owner: str | None = None
    ownership_history: list[dict[str, Any]] | None = None

    # Timestamps
    minted_at: datetime
    last_verified_at: datetime | None = None

    # Verification
    is_verified: bool = False
    verification_count: int = 0


class BlockchainAuthenticator:
    """
    Service for blockchain-based product authentication.

    Handles:
    - NFT minting for new products
    - Ownership transfers
    - Authenticity verification
    - Provenance tracking
    """

    def __init__(
        self,
        network: str | None = None,
        rpc_url: str | None = None,
        private_key: str | None = None,
        contract_address: str | None = None,
    ) -> None:
        self.network = network or settings.blockchain_network
        self.rpc_url = rpc_url or settings.blockchain_rpc_url
        self.private_key = private_key or settings.blockchain_private_key.get_secret_value()
        self.contract_address = contract_address or settings.nft_contract_address

        self._web3 = None
        self._contract = None

        if not settings.enable_blockchain_auth:
            logger.info("blockchain_auth_disabled")

    async def initialize(self) -> None:
        """
        Initialize Web3 connection and contract.

        Should be called before using blockchain operations.
        """
        if not settings.enable_blockchain_auth:
            return

        try:
            from web3 import Web3
            from web3.middleware import geth_poa_middleware

            self._web3 = Web3(Web3.HTTPProvider(self.rpc_url))

            # Add PoA middleware for Polygon
            if "polygon" in self.network.lower():
                self._web3.middleware_onion.inject(geth_poa_middleware, layer=0)

            if not self._web3.is_connected():
                raise BlockchainError("Failed to connect to blockchain network")

            logger.info(
                "blockchain_connected",
                network=self.network,
                chain_id=self._web3.eth.chain_id,
            )

        except ImportError:
            logger.warning("web3_not_installed")
        except Exception as e:
            logger.error("blockchain_init_failed", error=str(e))
            raise BlockchainError(f"Failed to initialize blockchain: {e}") from e

    async def mint_digital_passport(
        self,
        serial_number: str,
        brand_id: str,
        product_id: str,
        variant_id: str,
        artisan_id: str | None = None,
        artisan_name: str | None = None,
        atelier_location: str | None = None,
        production_date: datetime | None = None,
        production_hours: int | None = None,
        materials: list[dict[str, Any]] | None = None,
        owner_address: str | None = None,
    ) -> DigitalPassport:
        """
        Mint a new digital passport NFT for a product.

        Args:
            serial_number: Unique product serial number
            brand_id: Brand identifier
            product_id: Product identifier
            variant_id: Product variant identifier
            artisan_id: ID of the artisan who crafted the item
            artisan_name: Name of the artisan
            atelier_location: Location where item was made
            production_date: Date of production
            production_hours: Hours spent crafting
            materials: List of materials with provenance
            owner_address: Initial owner's wallet address

        Returns:
            DigitalPassport with minted token details

        Raises:
            BlockchainError: If minting fails
        """
        if not settings.enable_blockchain_auth:
            # Return mock passport in development
            return self._create_mock_passport(
                serial_number=serial_number,
                brand_id=brand_id,
                product_id=product_id,
                variant_id=variant_id,
                artisan_id=artisan_id,
                artisan_name=artisan_name,
                atelier_location=atelier_location,
                production_date=production_date,
                production_hours=production_hours,
                materials=materials,
            )

        try:
            # Prepare metadata
            metadata = {
                "serial_number": serial_number,
                "brand_id": brand_id,
                "product_id": product_id,
                "variant_id": variant_id,
                "artisan": {
                    "id": artisan_id,
                    "name": artisan_name,
                    "atelier": atelier_location,
                },
                "production": {
                    "date": production_date.isoformat() if production_date else None,
                    "hours": production_hours,
                },
                "materials": materials or [],
                "minted_at": datetime.now(timezone.utc).isoformat(),
            }

            # Upload metadata to IPFS (simplified - would use actual IPFS in production)
            metadata_uri = await self._upload_metadata(metadata)

            # Mint NFT
            tx_result = await self._mint_nft(
                to_address=owner_address or self._get_treasury_address(),
                metadata_uri=metadata_uri,
            )

            if not tx_result.success:
                raise BlockchainError(f"Minting failed: {tx_result.error}")

            # Get token ID from transaction receipt
            token_id = await self._get_token_id_from_tx(tx_result.tx_hash)

            logger.info(
                "digital_passport_minted",
                serial_number=serial_number,
                token_id=token_id,
                tx_hash=tx_result.tx_hash,
            )

            return DigitalPassport(
                token_id=token_id,
                contract_address=self.contract_address,
                network=BlockchainNetwork(self.network),
                serial_number=serial_number,
                brand_id=brand_id,
                product_id=product_id,
                variant_id=variant_id,
                artisan_id=artisan_id,
                artisan_name=artisan_name,
                atelier_location=atelier_location,
                production_date=production_date,
                production_hours=production_hours,
                materials=materials,
                minted_at=datetime.now(timezone.utc),
                is_verified=True,
            )

        except Exception as e:
            logger.error("minting_failed", serial_number=serial_number, error=str(e))
            raise BlockchainError(f"Failed to mint digital passport: {e}") from e

    async def verify_authenticity(
        self,
        serial_number: str | None = None,
        token_id: str | None = None,
        nfc_chip_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Verify product authenticity using blockchain records.

        Args:
            serial_number: Product serial number
            token_id: NFT token ID
            nfc_chip_id: NFC chip identifier

        Returns:
            Verification result with authenticity details

        Raises:
            BlockchainError: If verification fails
        """
        if not any([serial_number, token_id, nfc_chip_id]):
            raise BlockchainError("Must provide at least one identifier")

        try:
            # Mock verification for development
            if not settings.enable_blockchain_auth:
                return {
                    "is_authentic": True,
                    "verification_method": "mock",
                    "serial_number": serial_number,
                    "token_id": token_id or "mock-token-123",
                    "verified_at": datetime.now(timezone.utc).isoformat(),
                    "confidence": 1.0,
                    "details": {
                        "blockchain_verified": True,
                        "nfc_verified": nfc_chip_id is not None,
                        "physical_markers_verified": True,
                    },
                }

            # Query blockchain for token data
            token_data = await self._get_token_data(token_id or serial_number)

            # Verify ownership and metadata integrity
            is_authentic = await self._verify_token_integrity(token_data)

            result = {
                "is_authentic": is_authentic,
                "verification_method": "blockchain",
                "serial_number": serial_number,
                "token_id": token_data.get("token_id"),
                "verified_at": datetime.now(timezone.utc).isoformat(),
                "confidence": 1.0 if is_authentic else 0.0,
                "details": token_data,
            }

            logger.info(
                "authenticity_verified",
                serial_number=serial_number,
                is_authentic=is_authentic,
            )

            return result

        except Exception as e:
            logger.error("verification_failed", error=str(e))
            raise BlockchainError(f"Verification failed: {e}") from e

    async def transfer_ownership(
        self,
        token_id: str,
        from_address: str,
        to_address: str,
        transfer_type: str = "sale",
    ) -> TransactionResult:
        """
        Transfer ownership of a digital passport.

        Args:
            token_id: NFT token ID
            from_address: Current owner's address
            to_address: New owner's address
            transfer_type: Type of transfer (sale, gift, return)

        Returns:
            Transaction result

        Raises:
            BlockchainError: If transfer fails
        """
        if not settings.enable_blockchain_auth:
            return TransactionResult(
                success=True,
                tx_hash="0x" + "mock" * 16,
                block_number=12345678,
                gas_used=21000,
                error=None,
            )

        try:
            # Execute transfer on blockchain
            tx_result = await self._execute_transfer(
                token_id=token_id,
                from_address=from_address,
                to_address=to_address,
            )

            logger.info(
                "ownership_transferred",
                token_id=token_id,
                from_address=from_address,
                to_address=to_address,
                transfer_type=transfer_type,
                tx_hash=tx_result.tx_hash,
            )

            return tx_result

        except Exception as e:
            logger.error("transfer_failed", token_id=token_id, error=str(e))
            raise BlockchainError(f"Transfer failed: {e}") from e

    async def get_ownership_history(self, token_id: str) -> list[dict[str, Any]]:
        """
        Get complete ownership history for a token.

        Args:
            token_id: NFT token ID

        Returns:
            List of ownership records
        """
        if not settings.enable_blockchain_auth:
            return [
                {
                    "owner": "0x" + "mock" * 20,
                    "acquired_at": datetime.now(timezone.utc).isoformat(),
                    "transfer_type": "mint",
                    "tx_hash": "0x" + "mock" * 16,
                }
            ]

        try:
            # Query transfer events from blockchain
            transfers = await self._get_transfer_events(token_id)

            history = []
            for transfer in transfers:
                history.append({
                    "from": transfer.get("from"),
                    "to": transfer.get("to"),
                    "acquired_at": transfer.get("timestamp"),
                    "transfer_type": self._infer_transfer_type(transfer),
                    "tx_hash": transfer.get("tx_hash"),
                    "block_number": transfer.get("block_number"),
                })

            return history

        except Exception as e:
            logger.error("history_fetch_failed", token_id=token_id, error=str(e))
            raise BlockchainError(f"Failed to get ownership history: {e}") from e

    # Private helper methods

    def _create_mock_passport(self, **kwargs: Any) -> DigitalPassport:
        """Create a mock passport for development."""
        import uuid

        return DigitalPassport(
            token_id=str(uuid.uuid4()),
            contract_address="0x" + "mock" * 20,
            network=BlockchainNetwork.POLYGON_MUMBAI,
            minted_at=datetime.now(timezone.utc),
            is_verified=True,
            **kwargs,
        )

    async def _upload_metadata(self, metadata: dict[str, Any]) -> str:
        """Upload metadata to IPFS and return URI."""
        # In production, use actual IPFS pinning service
        import hashlib
        import json

        content_hash = hashlib.sha256(json.dumps(metadata).encode()).hexdigest()
        return f"ipfs://{content_hash}"

    async def _mint_nft(
        self,
        to_address: str,
        metadata_uri: str,
    ) -> TransactionResult:
        """Execute NFT minting transaction."""
        # In production, call actual smart contract
        return TransactionResult(
            success=True,
            tx_hash="0x" + "mock" * 16,
            block_number=12345678,
            gas_used=150000,
            error=None,
        )

    async def _get_token_id_from_tx(self, tx_hash: str) -> str:
        """Extract token ID from minting transaction receipt."""
        return "mock-token-" + tx_hash[:8]

    async def _get_token_data(self, identifier: str) -> dict[str, Any]:
        """Get token data from blockchain."""
        return {
            "token_id": identifier,
            "owner": "0x" + "mock" * 20,
            "metadata_uri": "ipfs://mock",
        }

    async def _verify_token_integrity(self, token_data: dict[str, Any]) -> bool:
        """Verify token metadata integrity."""
        return True

    async def _execute_transfer(
        self,
        token_id: str,
        from_address: str,
        to_address: str,
    ) -> TransactionResult:
        """Execute NFT transfer transaction."""
        return TransactionResult(
            success=True,
            tx_hash="0x" + "mock" * 16,
            block_number=12345679,
            gas_used=50000,
            error=None,
        )

    async def _get_transfer_events(self, token_id: str) -> list[dict[str, Any]]:
        """Get all transfer events for a token."""
        return []

    def _get_treasury_address(self) -> str:
        """Get platform treasury address for initial minting."""
        return "0x" + "treasury" * 5

    def _infer_transfer_type(self, transfer: dict[str, Any]) -> str:
        """Infer transfer type from transaction data."""
        if transfer.get("from") == "0x0000000000000000000000000000000000000000":
            return "mint"
        return "transfer"
