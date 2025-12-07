"""
Archive service for heritage preservation and exploration.

Manages the digitization, cataloging, and exploration of
luxury brand heritage collections.
"""

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError, NotFoundError
from src.core.logging import get_logger
from src.models.archive import (
    ArchiveCollection,
    ArchiveDesignElement,
    ArchiveItem,
    ArchiveItemCondition,
    ArchiveItemType,
)

logger = get_logger(__name__)


class ArchiveService:
    """
    Service for managing heritage archive operations.

    Handles cataloging, searching, and analysis of
    historical luxury fashion items.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_collection(
        self,
        name: str,
        slug: str,
        brand_id: str,
        description: str | None = None,
        collection_type: str | None = None,
        era: str | None = None,
        start_year: int | None = None,
        end_year: int | None = None,
        designer_name: str | None = None,
        curator_notes: str | None = None,
        is_public: bool = False,
        cover_image_url: str | None = None,
        tags: list[str] | None = None,
    ) -> ArchiveCollection:
        """
        Create a new archive collection.

        Args:
            name: Collection name
            slug: URL-friendly identifier
            brand_id: Brand that owns the collection
            description: Collection description
            collection_type: Type (designer_retrospective, decade, theme)
            era: Historical era
            start_year: Beginning year of collection
            end_year: End year of collection
            designer_name: Associated designer
            curator_notes: Curatorial notes
            is_public: Whether publicly visible
            cover_image_url: Cover image
            tags: Collection tags

        Returns:
            Created ArchiveCollection
        """
        # Check for duplicate slug
        existing = await self._get_collection_by_slug(slug)
        if existing:
            raise ConflictError(f"Collection with slug '{slug}' already exists")

        collection = ArchiveCollection(
            name=name,
            slug=slug,
            brand_id=brand_id,
            description=description,
            collection_type=collection_type,
            era=era,
            start_year=start_year,
            end_year=end_year,
            designer_name=designer_name,
            curator_notes=curator_notes,
            is_public=is_public,
            cover_image_url=cover_image_url,
            tags=tags,
        )

        self.session.add(collection)
        await self.session.flush()

        logger.info(
            "archive_collection_created",
            collection_id=collection.id,
            name=name,
        )

        return collection

    async def add_archive_item(
        self,
        title: str,
        archive_number: str,
        brand_id: str,
        item_type: ArchiveItemType,
        collection_id: str | None = None,
        description: str | None = None,
        creation_year: int | None = None,
        creation_date: date | None = None,
        designer_name: str | None = None,
        artisan_name: str | None = None,
        atelier_origin: str | None = None,
        materials: list[str] | None = None,
        techniques: list[str] | None = None,
        colors: list[str] | None = None,
        dimensions: dict[str, Any] | None = None,
        condition: ArchiveItemCondition | None = None,
        condition_notes: str | None = None,
        provenance: str | None = None,
        primary_image_url: str | None = None,
        image_urls: list[str] | None = None,
        design_elements: list[str] | None = None,
        tags: list[str] | None = None,
        is_public: bool = False,
    ) -> ArchiveItem:
        """
        Add a new item to the archive.

        Args:
            title: Item title
            archive_number: Unique archive identifier
            brand_id: Brand owning the item
            item_type: Type of archived item
            collection_id: Parent collection (optional)
            description: Item description
            creation_year: Year of creation
            creation_date: Exact creation date if known
            designer_name: Designer of the piece
            artisan_name: Artisan who created it
            atelier_origin: Atelier where created
            materials: List of materials used
            techniques: Craftsmanship techniques
            colors: Colors used
            dimensions: Dimensional information
            condition: Current condition
            condition_notes: Detailed condition notes
            provenance: Provenance history
            primary_image_url: Main image
            image_urls: Additional images
            design_elements: Design DNA elements present
            tags: Item tags
            is_public: Whether publicly visible

        Returns:
            Created ArchiveItem
        """
        # Check for duplicate archive number
        existing = await self._get_item_by_archive_number(archive_number)
        if existing:
            raise ConflictError(
                f"Item with archive number '{archive_number}' already exists"
            )

        item = ArchiveItem(
            title=title,
            archive_number=archive_number,
            brand_id=brand_id,
            item_type=item_type,
            collection_id=collection_id,
            description=description,
            creation_year=creation_year,
            creation_date=creation_date,
            designer_name=designer_name,
            artisan_name=artisan_name,
            atelier_origin=atelier_origin,
            materials=materials,
            techniques=techniques,
            colors=colors,
            dimensions=dimensions,
            condition=condition,
            condition_notes=condition_notes,
            provenance=provenance,
            primary_image_url=primary_image_url,
            image_urls=image_urls,
            design_elements=design_elements,
            tags=tags,
            is_public=is_public,
            access_level="internal" if not is_public else "public",
        )

        self.session.add(item)
        await self.session.flush()

        # Update collection item count
        if collection_id:
            await self._update_collection_count(collection_id)

        logger.info(
            "archive_item_created",
            item_id=item.id,
            archive_number=archive_number,
        )

        return item

    async def search_archive(
        self,
        brand_id: str,
        query: str | None = None,
        item_types: list[ArchiveItemType] | None = None,
        collection_id: str | None = None,
        designer_name: str | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        materials: list[str] | None = None,
        design_elements: list[str] | None = None,
        tags: list[str] | None = None,
        include_private: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ArchiveItem]:
        """
        Search the archive with various filters.

        Args:
            brand_id: Brand to search within
            query: Text search query
            item_types: Filter by item types
            collection_id: Filter by collection
            designer_name: Filter by designer
            year_from: Start year filter
            year_to: End year filter
            materials: Filter by materials
            design_elements: Filter by design elements
            tags: Filter by tags
            include_private: Include non-public items
            limit: Maximum results
            offset: Result offset

        Returns:
            List of matching ArchiveItems
        """
        stmt = select(ArchiveItem).where(ArchiveItem.brand_id == brand_id)

        if not include_private:
            stmt = stmt.where(ArchiveItem.is_public == True)

        if query:
            search_filter = or_(
                ArchiveItem.title.ilike(f"%{query}%"),
                ArchiveItem.description.ilike(f"%{query}%"),
                ArchiveItem.designer_name.ilike(f"%{query}%"),
            )
            stmt = stmt.where(search_filter)

        if item_types:
            stmt = stmt.where(ArchiveItem.item_type.in_(item_types))

        if collection_id:
            stmt = stmt.where(ArchiveItem.collection_id == collection_id)

        if designer_name:
            stmt = stmt.where(ArchiveItem.designer_name.ilike(f"%{designer_name}%"))

        if year_from:
            stmt = stmt.where(ArchiveItem.creation_year >= year_from)

        if year_to:
            stmt = stmt.where(ArchiveItem.creation_year <= year_to)

        if materials:
            stmt = stmt.where(ArchiveItem.materials.overlap(materials))

        if design_elements:
            stmt = stmt.where(ArchiveItem.design_elements.overlap(design_elements))

        if tags:
            stmt = stmt.where(ArchiveItem.tags.overlap(tags))

        stmt = stmt.order_by(
            ArchiveItem.creation_year.desc().nulls_last(),
            ArchiveItem.title.asc(),
        )
        stmt = stmt.offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_collection(
        self,
        collection_id: str,
    ) -> ArchiveCollection | None:
        """Get collection by ID."""
        result = await self.session.execute(
            select(ArchiveCollection).where(ArchiveCollection.id == collection_id)
        )
        return result.scalar_one_or_none()

    async def get_item(self, item_id: str) -> ArchiveItem | None:
        """Get archive item by ID."""
        result = await self.session.execute(
            select(ArchiveItem).where(ArchiveItem.id == item_id)
        )
        return result.scalar_one_or_none()

    async def get_collection_items(
        self,
        collection_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ArchiveItem]:
        """Get all items in a collection."""
        result = await self.session.execute(
            select(ArchiveItem)
            .where(ArchiveItem.collection_id == collection_id)
            .order_by(ArchiveItem.creation_year.desc().nulls_last())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_brand_collections(
        self,
        brand_id: str,
        include_private: bool = False,
    ) -> list[ArchiveCollection]:
        """Get all collections for a brand."""
        stmt = select(ArchiveCollection).where(
            ArchiveCollection.brand_id == brand_id
        )

        if not include_private:
            stmt = stmt.where(ArchiveCollection.is_public == True)

        stmt = stmt.order_by(ArchiveCollection.name.asc())

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def find_similar_items(
        self,
        item_id: str,
        limit: int = 10,
    ) -> list[ArchiveItem]:
        """
        Find items similar to a given item.

        Uses design elements, materials, and era for matching.
        """
        item = await self.get_item(item_id)
        if not item:
            raise NotFoundError("Archive item not found")

        # Build similarity query
        stmt = select(ArchiveItem).where(
            and_(
                ArchiveItem.id != item_id,
                ArchiveItem.brand_id == item.brand_id,
            )
        )

        # Prioritize items with matching design elements
        if item.design_elements:
            stmt = stmt.where(
                ArchiveItem.design_elements.overlap(item.design_elements)
            )

        stmt = stmt.limit(limit)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_item_ai_analysis(
        self,
        item_id: str,
        ai_description: str | None = None,
        ai_style_analysis: dict[str, Any] | None = None,
        ai_embedding_vector: list[float] | None = None,
        similar_items: list[str] | None = None,
    ) -> ArchiveItem:
        """Update AI-generated analysis for an item."""
        item = await self.get_item(item_id)
        if not item:
            raise NotFoundError("Archive item not found")

        if ai_description:
            item.ai_description = ai_description
        if ai_style_analysis:
            item.ai_style_analysis = ai_style_analysis
        if ai_embedding_vector:
            item.ai_embedding_vector = ai_embedding_vector
        if similar_items:
            item.similar_items = similar_items

        await self.session.flush()

        logger.info("archive_item_ai_updated", item_id=item_id)

        return item

    async def record_view(self, item_id: str) -> None:
        """Record a view of an archive item."""
        item = await self.get_item(item_id)
        if item:
            item.view_count += 1
            await self.session.flush()

    async def get_archive_statistics(
        self,
        brand_id: str,
    ) -> dict[str, Any]:
        """Get comprehensive archive statistics."""
        # Total items
        total_result = await self.session.execute(
            select(func.count(ArchiveItem.id))
            .where(ArchiveItem.brand_id == brand_id)
        )
        total_items = total_result.scalar() or 0

        # Items by type
        type_counts = {}
        for item_type in ArchiveItemType:
            result = await self.session.execute(
                select(func.count(ArchiveItem.id))
                .where(
                    and_(
                        ArchiveItem.brand_id == brand_id,
                        ArchiveItem.item_type == item_type,
                    )
                )
            )
            type_counts[item_type.value] = result.scalar() or 0

        # Collection count
        collection_result = await self.session.execute(
            select(func.count(ArchiveCollection.id))
            .where(ArchiveCollection.brand_id == brand_id)
        )
        total_collections = collection_result.scalar() or 0

        # Year range
        year_result = await self.session.execute(
            select(
                func.min(ArchiveItem.creation_year),
                func.max(ArchiveItem.creation_year),
            )
            .where(ArchiveItem.brand_id == brand_id)
        )
        year_row = year_result.one()

        return {
            "total_items": total_items,
            "total_collections": total_collections,
            "items_by_type": type_counts,
            "earliest_year": year_row[0],
            "latest_year": year_row[1],
        }

    # Private helper methods

    async def _get_collection_by_slug(
        self,
        slug: str,
    ) -> ArchiveCollection | None:
        """Get collection by slug."""
        result = await self.session.execute(
            select(ArchiveCollection).where(ArchiveCollection.slug == slug)
        )
        return result.scalar_one_or_none()

    async def _get_item_by_archive_number(
        self,
        archive_number: str,
    ) -> ArchiveItem | None:
        """Get item by archive number."""
        result = await self.session.execute(
            select(ArchiveItem).where(ArchiveItem.archive_number == archive_number)
        )
        return result.scalar_one_or_none()

    async def _update_collection_count(self, collection_id: str) -> None:
        """Update item count for a collection."""
        result = await self.session.execute(
            select(func.count(ArchiveItem.id))
            .where(ArchiveItem.collection_id == collection_id)
        )
        count = result.scalar() or 0

        collection = await self.get_collection(collection_id)
        if collection:
            collection.item_count = count
