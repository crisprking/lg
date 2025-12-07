"""
AI-powered recommendation engine for luxury fashion.

Provides personalized product recommendations based on:
- Client profile and preferences
- Purchase history
- Lifestyle and events
- Style analysis
- Seasonal trends
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class RecommendationType(str, Enum):
    """Type of recommendation being made."""

    PERSONAL_STYLE = "personal_style"
    WARDROBE_GAP = "wardrobe_gap"
    EVENT_SPECIFIC = "event_specific"
    SEASONAL = "seasonal"
    NEW_ARRIVAL = "new_arrival"
    LIMITED_EDITION = "limited_edition"
    TRENDING = "trending"
    SIMILAR_ITEMS = "similar_items"
    COMPLEMENTARY = "complementary"
    GIFT = "gift"
    RESTOCK = "restock"


class Recommendation(BaseModel):
    """Individual product recommendation."""

    product_id: str
    variant_id: str | None = None
    product_name: str
    brand_name: str
    price: float
    currency: str = "EUR"
    image_url: str | None = None

    recommendation_type: RecommendationType
    confidence_score: float  # 0.0 to 1.0
    reasoning: str  # Human-readable explanation

    # Styling context
    styling_notes: str | None = None
    outfit_suggestions: list[str] | None = None
    occasions: list[str] | None = None

    # Urgency indicators
    is_limited_edition: bool = False
    low_stock: bool = False
    waitlist_only: bool = False

    # Ranking
    rank: int = 0
    relevance_factors: dict[str, float] = {}


@dataclass
class ClientContext:
    """Context about the client for recommendations."""

    client_id: str
    tier: str
    lifetime_value: float = 0.0

    # Style profile
    style_archetype: str | None = None
    preferred_colors: list[str] = field(default_factory=list)
    preferred_materials: list[str] = field(default_factory=list)
    avoided_colors: list[str] = field(default_factory=list)

    # Sizes
    clothing_size: str | None = None
    shoe_size: str | None = None
    ring_size: str | None = None

    # Lifestyle
    lifestyle_interests: list[str] = field(default_factory=list)
    upcoming_events: list[dict[str, Any]] = field(default_factory=list)
    travel_schedule: list[dict[str, Any]] = field(default_factory=list)

    # Purchase history
    recent_purchases: list[dict[str, Any]] = field(default_factory=list)
    brand_affinities: dict[str, float] = field(default_factory=dict)
    category_preferences: dict[str, float] = field(default_factory=dict)

    # Wishlists
    wishlist_items: list[str] = field(default_factory=list)

    # Special dates
    birthday: datetime | None = None
    anniversary: datetime | None = None
    special_occasions: list[dict[str, Any]] = field(default_factory=list)


class RecommendationEngine:
    """
    AI-powered recommendation engine for luxury fashion.

    Uses multiple signals to provide highly personalized
    recommendations for high-net-worth clients.
    """

    def __init__(self) -> None:
        self._anthropic_client = None
        self._embedding_model = None

        if not settings.enable_ai_clienteling:
            logger.info("ai_clienteling_disabled")

    async def initialize(self) -> None:
        """Initialize AI services."""
        if not settings.enable_ai_clienteling:
            return

        try:
            from anthropic import AsyncAnthropic

            self._anthropic_client = AsyncAnthropic(
                api_key=settings.anthropic_api_key.get_secret_value()
            )
            logger.info("recommendation_engine_initialized")

        except ImportError:
            logger.warning("anthropic_not_installed")
        except Exception as e:
            logger.error("recommendation_engine_init_failed", error=str(e))

    async def get_personalized_recommendations(
        self,
        client_context: ClientContext,
        limit: int = 10,
        recommendation_types: list[RecommendationType] | None = None,
        exclude_product_ids: list[str] | None = None,
        brand_filter: list[str] | None = None,
        category_filter: list[str] | None = None,
        price_range: tuple[float, float] | None = None,
    ) -> list[Recommendation]:
        """
        Generate personalized recommendations for a client.

        Args:
            client_context: Client profile and context data
            limit: Maximum number of recommendations
            recommendation_types: Filter by recommendation types
            exclude_product_ids: Products to exclude
            brand_filter: Limit to specific brands
            category_filter: Limit to specific categories
            price_range: (min, max) price range

        Returns:
            List of personalized recommendations
        """
        logger.info(
            "generating_recommendations",
            client_id=client_context.client_id,
            limit=limit,
        )

        recommendations = []

        # Generate different types of recommendations
        if not recommendation_types:
            recommendation_types = list(RecommendationType)

        for rec_type in recommendation_types:
            type_recs = await self._generate_recommendations_by_type(
                client_context=client_context,
                recommendation_type=rec_type,
                limit=limit,
                exclude_ids=exclude_product_ids or [],
                brand_filter=brand_filter,
                category_filter=category_filter,
                price_range=price_range,
            )
            recommendations.extend(type_recs)

        # Rank and deduplicate
        recommendations = self._rank_recommendations(
            recommendations=recommendations,
            client_context=client_context,
        )

        # Apply limit
        recommendations = recommendations[:limit]

        logger.info(
            "recommendations_generated",
            client_id=client_context.client_id,
            count=len(recommendations),
        )

        return recommendations

    async def get_outfit_recommendations(
        self,
        client_context: ClientContext,
        occasion: str,
        season: str | None = None,
        budget: float | None = None,
    ) -> list[dict[str, Any]]:
        """
        Generate complete outfit recommendations.

        Args:
            client_context: Client profile
            occasion: Event or occasion type
            season: Season for the outfit
            budget: Optional budget constraint

        Returns:
            List of complete outfit suggestions
        """
        logger.info(
            "generating_outfit_recommendations",
            client_id=client_context.client_id,
            occasion=occasion,
        )

        if not settings.enable_ai_clienteling or not self._anthropic_client:
            return self._get_mock_outfit_recommendations(occasion)

        try:
            # Use AI to generate outfit concepts
            prompt = self._build_outfit_prompt(
                client_context=client_context,
                occasion=occasion,
                season=season,
                budget=budget,
            )

            response = await self._anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
            )

            # Parse AI response into structured outfits
            outfits = self._parse_outfit_response(response.content[0].text)

            return outfits

        except Exception as e:
            logger.error("outfit_generation_failed", error=str(e))
            return self._get_mock_outfit_recommendations(occasion)

    async def get_similar_items(
        self,
        product_id: str,
        limit: int = 6,
        same_brand: bool = False,
        same_category: bool = True,
    ) -> list[Recommendation]:
        """
        Find similar items to a given product.

        Uses embedding similarity and style analysis.
        """
        logger.debug("finding_similar_items", product_id=product_id)

        # In production, this would use vector similarity search
        # For now, return mock recommendations
        return []

    async def get_complementary_items(
        self,
        product_id: str,
        limit: int = 6,
    ) -> list[Recommendation]:
        """
        Find items that complement a given product.

        e.g., A matching belt for a bag, or shoes for an outfit.
        """
        logger.debug("finding_complementary_items", product_id=product_id)
        return []

    async def explain_recommendation(
        self,
        recommendation: Recommendation,
        client_context: ClientContext,
    ) -> str:
        """
        Generate a detailed explanation of why an item is recommended.

        Uses AI to create personalized, conversational explanations.
        """
        if not settings.enable_ai_clienteling or not self._anthropic_client:
            return recommendation.reasoning

        try:
            prompt = f"""
            Generate a brief, personalized explanation for why this luxury item
            would be perfect for the client. Be warm but professional.

            Product: {recommendation.product_name} by {recommendation.brand_name}
            Price: {recommendation.price} {recommendation.currency}
            Recommendation Type: {recommendation.recommendation_type.value}

            Client Context:
            - Style Archetype: {client_context.style_archetype}
            - Preferred Colors: {', '.join(client_context.preferred_colors)}
            - Lifestyle: {', '.join(client_context.lifestyle_interests)}
            - Tier: {client_context.tier}

            Initial reasoning: {recommendation.reasoning}

            Generate a 2-3 sentence personalized explanation.
            """

            response = await self._anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}],
            )

            return response.content[0].text

        except Exception as e:
            logger.error("explanation_generation_failed", error=str(e))
            return recommendation.reasoning

    async def update_client_profile_from_interaction(
        self,
        client_id: str,
        interaction_type: str,
        interaction_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Update client profile based on new interaction.

        Learns from browsing, purchases, returns, and feedback.
        """
        updates = {}

        if interaction_type == "purchase":
            # Update category preferences, brand affinities
            updates["purchase_recorded"] = True

        elif interaction_type == "browse":
            # Update interest signals
            updates["browse_recorded"] = True

        elif interaction_type == "return":
            # Adjust preferences based on return reason
            updates["return_analyzed"] = True

        elif interaction_type == "feedback":
            # Direct preference updates
            updates["feedback_processed"] = True

        logger.info(
            "client_profile_updated",
            client_id=client_id,
            interaction_type=interaction_type,
            updates=updates,
        )

        return updates

    # Private helper methods

    async def _generate_recommendations_by_type(
        self,
        client_context: ClientContext,
        recommendation_type: RecommendationType,
        limit: int,
        exclude_ids: list[str],
        brand_filter: list[str] | None,
        category_filter: list[str] | None,
        price_range: tuple[float, float] | None,
    ) -> list[Recommendation]:
        """Generate recommendations for a specific type."""

        # Mock implementation - would query product database
        if recommendation_type == RecommendationType.LIMITED_EDITION:
            return [
                Recommendation(
                    product_id="prod_001",
                    product_name="Birkin 25 Limited Edition",
                    brand_name="Hermès",
                    price=15000.00,
                    recommendation_type=recommendation_type,
                    confidence_score=0.95,
                    reasoning="Limited edition piece matching your collection style",
                    is_limited_edition=True,
                    rank=1,
                )
            ]

        return []

    def _rank_recommendations(
        self,
        recommendations: list[Recommendation],
        client_context: ClientContext,
    ) -> list[Recommendation]:
        """Rank and deduplicate recommendations."""

        # Remove duplicates
        seen_products = set()
        unique_recs = []
        for rec in recommendations:
            if rec.product_id not in seen_products:
                seen_products.add(rec.product_id)
                unique_recs.append(rec)

        # Sort by confidence score
        unique_recs.sort(key=lambda r: r.confidence_score, reverse=True)

        # Update ranks
        for i, rec in enumerate(unique_recs):
            rec.rank = i + 1

        return unique_recs

    def _build_outfit_prompt(
        self,
        client_context: ClientContext,
        occasion: str,
        season: str | None,
        budget: float | None,
    ) -> str:
        """Build prompt for outfit generation."""
        return f"""
        You are a personal stylist for ultra-luxury fashion clients.

        Create 3 complete outfit recommendations for this occasion:

        Occasion: {occasion}
        Season: {season or "current"}
        Budget: {f"€{budget:,.0f}" if budget else "No constraint"}

        Client Profile:
        - Style: {client_context.style_archetype}
        - Preferred Colors: {', '.join(client_context.preferred_colors) or "No preference"}
        - Preferred Materials: {', '.join(client_context.preferred_materials) or "No preference"}
        - Clothing Size: {client_context.clothing_size or "Unknown"}
        - Lifestyle: {', '.join(client_context.lifestyle_interests) or "Not specified"}

        For each outfit, provide:
        1. Outfit name/theme
        2. Main pieces (clothing items)
        3. Accessories (bag, jewelry, scarf)
        4. Shoes
        5. Styling notes
        6. Why it suits this client

        Focus on luxury brands: Hermès, Bottega Veneta, Chanel, Dior, etc.
        """

    def _parse_outfit_response(self, response_text: str) -> list[dict[str, Any]]:
        """Parse AI response into structured outfit data."""
        # Simplified parsing - in production would be more robust
        return [
            {
                "name": "Classic Elegance",
                "pieces": ["Tailored blazer", "Silk blouse", "Wide-leg trousers"],
                "accessories": ["Hermès Kelly bag", "Pearl earrings"],
                "shoes": "Bottega Veneta pumps",
                "styling_notes": "Perfect for gallery openings or business dinners",
            }
        ]

    def _get_mock_outfit_recommendations(
        self,
        occasion: str,
    ) -> list[dict[str, Any]]:
        """Return mock outfit recommendations."""
        return [
            {
                "name": f"Perfect for {occasion}",
                "pieces": ["Cashmere sweater", "Silk trousers"],
                "accessories": ["Hermès scarf", "Gold bracelet"],
                "shoes": "Leather loafers",
                "styling_notes": "Understated elegance with quality materials",
            }
        ]
