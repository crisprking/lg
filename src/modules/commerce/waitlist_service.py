"""
Waitlist management service for exclusive products.

Handles waitlist entries, allocation, and notifications
for high-demand luxury items.
"""

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError, NotFoundError, WaitlistError
from src.core.logging import get_logger
from src.models.waitlist import (
    WaitlistAllocationRule,
    WaitlistEntry,
    WaitlistPriority,
    WaitlistStatus,
)

logger = get_logger(__name__)


class WaitlistService:
    """
    Service for managing product waitlists.

    Handles the complete waitlist lifecycle including:
    - Entry creation and management
    - Priority scoring and allocation
    - Offer management and notifications
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add_to_waitlist(
        self,
        client_id: str,
        product_id: str,
        brand_id: str,
        variant_id: str | None = None,
        preferred_color: str | None = None,
        preferred_material: str | None = None,
        preferred_size: str | None = None,
        preferred_hardware: str | None = None,
        flexible_on_specs: bool = False,
        needed_by_date: datetime | None = None,
        is_gift: bool = False,
        occasion: str | None = None,
        client_notes: str | None = None,
    ) -> WaitlistEntry:
        """
        Add a client to a product waitlist.

        Args:
            client_id: Client requesting the product
            product_id: Product to waitlist
            brand_id: Brand of the product
            variant_id: Specific variant if known
            preferred_color: Preferred color
            preferred_material: Preferred material
            preferred_size: Preferred size
            preferred_hardware: Preferred hardware finish
            flexible_on_specs: Whether client is flexible on specifications
            needed_by_date: Date by which client needs the product
            is_gift: Whether this is for a gift
            occasion: Special occasion if applicable
            client_notes: Additional notes from client

        Returns:
            Created WaitlistEntry

        Raises:
            ConflictError: If client already on waitlist for this product
        """
        # Check for existing entry
        existing = await self._get_existing_entry(client_id, product_id)
        if existing and existing.status == WaitlistStatus.ACTIVE:
            raise ConflictError("Client is already on the waitlist for this product")

        # Calculate initial priority based on client tier and history
        priority = await self._calculate_initial_priority(client_id, brand_id)

        # Calculate position in queue
        position = await self._get_next_position(product_id, brand_id)

        entry = WaitlistEntry(
            client_id=client_id,
            product_id=product_id,
            brand_id=brand_id,
            variant_id=variant_id,
            status=WaitlistStatus.ACTIVE,
            priority=priority,
            position=position,
            preferred_color=preferred_color,
            preferred_material=preferred_material,
            preferred_size=preferred_size,
            preferred_hardware=preferred_hardware,
            flexible_on_specs=flexible_on_specs,
            requested_at=datetime.now(timezone.utc),
            needed_by_date=needed_by_date,
            is_gift=is_gift,
            occasion=occasion,
            client_notes=client_notes,
            status_history=[
                {
                    "status": WaitlistStatus.ACTIVE.value,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "notes": "Added to waitlist",
                }
            ],
        )

        self.session.add(entry)
        await self.session.flush()

        logger.info(
            "waitlist_entry_created",
            entry_id=entry.id,
            client_id=client_id,
            product_id=product_id,
            position=position,
        )

        return entry

    async def get_waitlist_entries(
        self,
        product_id: str | None = None,
        brand_id: str | None = None,
        client_id: str | None = None,
        status: WaitlistStatus | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[WaitlistEntry]:
        """Get waitlist entries with optional filters."""
        query = select(WaitlistEntry)

        if product_id:
            query = query.where(WaitlistEntry.product_id == product_id)
        if brand_id:
            query = query.where(WaitlistEntry.brand_id == brand_id)
        if client_id:
            query = query.where(WaitlistEntry.client_id == client_id)
        if status:
            query = query.where(WaitlistEntry.status == status)

        query = query.order_by(
            WaitlistEntry.priority.desc(),
            WaitlistEntry.allocation_score.desc(),
            WaitlistEntry.requested_at.asc(),
        )
        query = query.offset(offset).limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def allocate_to_waitlist(
        self,
        product_id: str,
        brand_id: str,
        variant_id: str,
        quantity: int = 1,
    ) -> list[WaitlistEntry]:
        """
        Allocate available inventory to waitlisted clients.

        Uses scoring algorithm to determine allocation priority.

        Args:
            product_id: Product that became available
            brand_id: Brand of the product
            variant_id: Specific variant available
            quantity: Number of units available

        Returns:
            List of entries that received offers
        """
        logger.info(
            "allocating_to_waitlist",
            product_id=product_id,
            variant_id=variant_id,
            quantity=quantity,
        )

        # Get active entries for this product
        entries = await self.get_waitlist_entries(
            product_id=product_id,
            brand_id=brand_id,
            status=WaitlistStatus.ACTIVE,
        )

        if not entries:
            return []

        # Filter entries that match the available variant
        matching_entries = [
            e for e in entries
            if self._entry_matches_variant(e, variant_id)
        ]

        # Get allocation rules
        rules = await self._get_allocation_rules(brand_id, product_id)

        # Score and rank entries
        scored_entries = await self._score_entries(matching_entries, rules)

        # Allocate to top entries
        allocated = []
        for entry in scored_entries[:quantity]:
            await self._create_offer(entry, variant_id)
            allocated.append(entry)

        logger.info(
            "waitlist_allocated",
            product_id=product_id,
            allocated_count=len(allocated),
        )

        return allocated

    async def respond_to_offer(
        self,
        entry_id: str,
        accept: bool,
        decline_reason: str | None = None,
    ) -> WaitlistEntry:
        """
        Process client's response to a waitlist offer.

        Args:
            entry_id: Waitlist entry ID
            accept: Whether client accepts the offer
            decline_reason: Reason if declining

        Returns:
            Updated waitlist entry
        """
        entry = await self._get_entry(entry_id)
        if not entry:
            raise NotFoundError("Waitlist entry not found")

        if entry.status != WaitlistStatus.OFFERED:
            raise WaitlistError("Entry is not in offered status")

        now = datetime.now(timezone.utc)

        if accept:
            entry.status = WaitlistStatus.ACCEPTED
            entry.offer_response_at = now
            await self._add_status_history(entry, "Client accepted offer")
        else:
            entry.status = WaitlistStatus.DECLINED
            entry.offer_response_at = now
            entry.offer_notes = decline_reason
            await self._add_status_history(
                entry, f"Client declined: {decline_reason or 'No reason given'}"
            )

            # Move offer to next in queue
            await self._offer_to_next(entry.product_id, entry.brand_id)

        await self.session.flush()

        logger.info(
            "offer_response_processed",
            entry_id=entry_id,
            accepted=accept,
        )

        return entry

    async def cancel_waitlist_entry(
        self,
        entry_id: str,
        reason: str | None = None,
    ) -> WaitlistEntry:
        """Cancel a waitlist entry."""
        entry = await self._get_entry(entry_id)
        if not entry:
            raise NotFoundError("Waitlist entry not found")

        entry.status = WaitlistStatus.CANCELLED
        await self._add_status_history(entry, f"Cancelled: {reason or 'Client request'}")

        await self.session.flush()

        logger.info("waitlist_entry_cancelled", entry_id=entry_id)

        return entry

    async def mark_fulfilled(
        self,
        entry_id: str,
        order_id: str,
    ) -> WaitlistEntry:
        """Mark a waitlist entry as fulfilled after purchase."""
        entry = await self._get_entry(entry_id)
        if not entry:
            raise NotFoundError("Waitlist entry not found")

        entry.status = WaitlistStatus.FULFILLED
        entry.fulfilled_at = datetime.now(timezone.utc)
        entry.order_id = order_id
        await self._add_status_history(entry, f"Fulfilled with order {order_id}")

        await self.session.flush()

        logger.info(
            "waitlist_entry_fulfilled",
            entry_id=entry_id,
            order_id=order_id,
        )

        return entry

    async def get_waitlist_stats(
        self,
        product_id: str,
        brand_id: str,
    ) -> dict[str, Any]:
        """Get statistics for a product's waitlist."""
        # Count by status
        status_counts = {}
        for status in WaitlistStatus:
            result = await self.session.execute(
                select(func.count(WaitlistEntry.id))
                .where(
                    and_(
                        WaitlistEntry.product_id == product_id,
                        WaitlistEntry.brand_id == brand_id,
                        WaitlistEntry.status == status,
                    )
                )
            )
            status_counts[status.value] = result.scalar() or 0

        # Average wait time for fulfilled entries
        result = await self.session.execute(
            select(
                func.avg(
                    func.extract(
                        "epoch",
                        WaitlistEntry.fulfilled_at - WaitlistEntry.requested_at,
                    )
                )
            )
            .where(
                and_(
                    WaitlistEntry.product_id == product_id,
                    WaitlistEntry.brand_id == brand_id,
                    WaitlistEntry.status == WaitlistStatus.FULFILLED,
                )
            )
        )
        avg_wait_seconds = result.scalar() or 0
        avg_wait_days = avg_wait_seconds / 86400 if avg_wait_seconds else 0

        return {
            "product_id": product_id,
            "status_counts": status_counts,
            "total_active": status_counts.get(WaitlistStatus.ACTIVE.value, 0),
            "total_fulfilled": status_counts.get(WaitlistStatus.FULFILLED.value, 0),
            "average_wait_days": round(avg_wait_days, 1),
        }

    async def expire_old_offers(self) -> int:
        """Expire offers that have passed their deadline."""
        now = datetime.now(timezone.utc)

        result = await self.session.execute(
            select(WaitlistEntry)
            .where(
                and_(
                    WaitlistEntry.status == WaitlistStatus.OFFERED,
                    WaitlistEntry.offer_expires_at < now,
                )
            )
        )
        expired_entries = result.scalars().all()

        for entry in expired_entries:
            entry.status = WaitlistStatus.EXPIRED
            await self._add_status_history(entry, "Offer expired")
            # Offer to next person
            await self._offer_to_next(entry.product_id, entry.brand_id)

        await self.session.flush()

        if expired_entries:
            logger.info("expired_offers_count", count=len(expired_entries))

        return len(expired_entries)

    # Private helper methods

    async def _get_entry(self, entry_id: str) -> WaitlistEntry | None:
        """Get waitlist entry by ID."""
        result = await self.session.execute(
            select(WaitlistEntry).where(WaitlistEntry.id == entry_id)
        )
        return result.scalar_one_or_none()

    async def _get_existing_entry(
        self,
        client_id: str,
        product_id: str,
    ) -> WaitlistEntry | None:
        """Check for existing active waitlist entry."""
        result = await self.session.execute(
            select(WaitlistEntry)
            .where(
                and_(
                    WaitlistEntry.client_id == client_id,
                    WaitlistEntry.product_id == product_id,
                    WaitlistEntry.status == WaitlistStatus.ACTIVE,
                )
            )
        )
        return result.scalar_one_or_none()

    async def _calculate_initial_priority(
        self,
        client_id: str,
        brand_id: str,
    ) -> WaitlistPriority:
        """Calculate initial priority based on client profile."""
        # In production, would check client tier, lifetime value, etc.
        # For now, return standard priority
        return WaitlistPriority.STANDARD

    async def _get_next_position(
        self,
        product_id: str,
        brand_id: str,
    ) -> int:
        """Get next position in waitlist queue."""
        result = await self.session.execute(
            select(func.max(WaitlistEntry.position))
            .where(
                and_(
                    WaitlistEntry.product_id == product_id,
                    WaitlistEntry.brand_id == brand_id,
                )
            )
        )
        max_position = result.scalar() or 0
        return max_position + 1

    async def _get_allocation_rules(
        self,
        brand_id: str,
        product_id: str,
    ) -> list[WaitlistAllocationRule]:
        """Get allocation rules for a product."""
        result = await self.session.execute(
            select(WaitlistAllocationRule)
            .where(
                and_(
                    WaitlistAllocationRule.brand_id == brand_id,
                    WaitlistAllocationRule.is_active == True,
                )
            )
            .order_by(WaitlistAllocationRule.priority_order)
        )
        return list(result.scalars().all())

    async def _score_entries(
        self,
        entries: list[WaitlistEntry],
        rules: list[WaitlistAllocationRule],
    ) -> list[WaitlistEntry]:
        """Score and sort entries based on allocation rules."""
        # Default weights if no rules defined
        default_weights = {
            "priority": 30,
            "wait_time": 25,
            "client_tier": 25,
            "lifetime_value": 20,
        }

        weights = default_weights
        if rules:
            weights = rules[0].scoring_weights

        for entry in entries:
            score = 0

            # Priority score
            priority_scores = {
                WaitlistPriority.PRIORITY: 100,
                WaitlistPriority.VIP: 80,
                WaitlistPriority.HIGH: 60,
                WaitlistPriority.ELEVATED: 40,
                WaitlistPriority.STANDARD: 20,
            }
            score += priority_scores.get(entry.priority, 20) * weights.get("priority", 30) / 100

            # Wait time score (longer wait = higher score)
            days_waiting = (datetime.now(timezone.utc) - entry.requested_at).days
            wait_score = min(100, days_waiting * 2)  # Cap at 100
            score += wait_score * weights.get("wait_time", 25) / 100

            entry.allocation_score = int(score)
            entry.score_factors = {
                "priority": priority_scores.get(entry.priority, 20),
                "wait_days": days_waiting,
                "total": score,
            }

        # Sort by score descending
        entries.sort(key=lambda e: e.allocation_score, reverse=True)

        return entries

    def _entry_matches_variant(
        self,
        entry: WaitlistEntry,
        variant_id: str,
    ) -> bool:
        """Check if entry matches the available variant."""
        # If entry has specific variant requirement
        if entry.variant_id and entry.variant_id != variant_id:
            return False

        # If flexible, always match
        if entry.flexible_on_specs:
            return True

        # Otherwise, would check color/material/size matching
        # Simplified for now
        return True

    async def _create_offer(
        self,
        entry: WaitlistEntry,
        variant_id: str,
    ) -> None:
        """Create an offer for a waitlist entry."""
        now = datetime.now(timezone.utc)

        entry.status = WaitlistStatus.OFFERED
        entry.offered_at = now
        entry.offer_expires_at = now + timedelta(hours=48)
        entry.offered_variant_id = variant_id
        entry.notification_count += 1
        entry.last_notification_at = now

        await self._add_status_history(entry, f"Offer created for variant {variant_id}")

    async def _offer_to_next(
        self,
        product_id: str,
        brand_id: str,
    ) -> None:
        """Offer product to next person in queue."""
        entries = await self.get_waitlist_entries(
            product_id=product_id,
            brand_id=brand_id,
            status=WaitlistStatus.ACTIVE,
            limit=1,
        )
        if entries:
            # In production, would trigger notification
            pass

    async def _add_status_history(
        self,
        entry: WaitlistEntry,
        notes: str,
    ) -> None:
        """Add entry to status history."""
        history = entry.status_history or []
        history.append({
            "status": entry.status.value,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "notes": notes,
        })
        entry.status_history = history
