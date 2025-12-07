"""
Style analysis service for luxury fashion clienteling.

Uses AI to analyze and understand client style preferences
for personalized recommendations and outfit curation.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class StyleArchetype(str, Enum):
    """Client style archetypes."""

    CLASSIC_ELEGANCE = "classic_elegance"
    MODERN_MINIMALIST = "modern_minimalist"
    BOLD_STATEMENT = "bold_statement"
    ROMANTIC_FEMININE = "romantic_feminine"
    EDGY_AVANT_GARDE = "edgy_avant_garde"
    BOHEMIAN_LUXE = "bohemian_luxe"
    SPORTY_CHIC = "sporty_chic"
    POWER_DRESSING = "power_dressing"
    QUIET_LUXURY = "quiet_luxury"
    MAXIMALIST = "maximalist"


class ColorFamily(str, Enum):
    """Color preference families."""

    NEUTRALS = "neutrals"  # Black, white, grey, beige
    EARTH_TONES = "earth_tones"  # Brown, tan, olive
    JEWEL_TONES = "jewel_tones"  # Emerald, sapphire, ruby
    PASTELS = "pastels"  # Soft pink, lavender, mint
    BOLD_BRIGHTS = "bold_brights"  # Red, yellow, electric blue
    MONOCHROME = "monochrome"  # Black and white only


class StyleProfile(BaseModel):
    """Comprehensive style profile for a client."""

    client_id: str

    # Primary style
    primary_archetype: StyleArchetype
    secondary_archetypes: list[StyleArchetype] = []
    archetype_confidence: float = 0.0

    # Color preferences
    color_family: ColorFamily
    preferred_colors: list[str] = []
    avoided_colors: list[str] = []
    color_confidence: float = 0.0

    # Material preferences
    preferred_materials: list[str] = []
    avoided_materials: list[str] = []

    # Silhouette preferences
    preferred_silhouettes: list[str] = []
    body_type_considerations: str | None = None

    # Brand affinity
    brand_affinities: dict[str, float] = {}  # brand_id -> affinity score

    # Occasion preferences
    occasion_styles: dict[str, str] = {}  # occasion -> style notes

    # Evolution tracking
    style_evolution: list[dict[str, Any]] = []

    # AI-generated insights
    ai_style_summary: str | None = None
    ai_recommendations: list[str] = []


@dataclass
class PurchaseForAnalysis:
    """Purchase data for style analysis."""

    product_id: str
    product_name: str
    brand_name: str
    category: str
    color: str | None = None
    material: str | None = None
    price: float = 0.0
    purchase_date: str | None = None
    return_status: str | None = None
    rating: int | None = None  # Client rating if available


@dataclass
class StyleAnalysisInput:
    """Input data for style analysis."""

    client_id: str
    purchases: list[PurchaseForAnalysis] = field(default_factory=list)
    wishlist_items: list[dict[str, Any]] = field(default_factory=list)
    browsing_history: list[dict[str, Any]] = field(default_factory=list)
    explicit_preferences: dict[str, Any] = field(default_factory=dict)
    lifestyle_data: dict[str, Any] = field(default_factory=dict)


class StyleAnalyzer:
    """
    AI-powered style analysis service.

    Analyzes purchase history, preferences, and behavior
    to understand and predict client style preferences.
    """

    def __init__(self) -> None:
        self._anthropic_client = None
        logger.info("style_analyzer_initialized")

    async def initialize(self) -> None:
        """Initialize AI services."""
        if not settings.enable_ai_clienteling:
            return

        try:
            from anthropic import AsyncAnthropic

            self._anthropic_client = AsyncAnthropic(
                api_key=settings.anthropic_api_key.get_secret_value()
            )

        except ImportError:
            logger.warning("anthropic_not_installed")
        except Exception as e:
            logger.error("style_analyzer_init_failed", error=str(e))

    async def analyze_client_style(
        self,
        analysis_input: StyleAnalysisInput,
    ) -> StyleProfile:
        """
        Perform comprehensive style analysis for a client.

        Args:
            analysis_input: All available data about the client

        Returns:
            Complete style profile
        """
        logger.info("analyzing_client_style", client_id=analysis_input.client_id)

        # Analyze color preferences
        color_analysis = await self._analyze_color_preferences(analysis_input)

        # Determine style archetype
        archetype_analysis = await self._determine_style_archetype(analysis_input)

        # Analyze material preferences
        material_prefs = self._analyze_material_preferences(analysis_input)

        # Calculate brand affinities
        brand_affinities = self._calculate_brand_affinities(analysis_input)

        # Generate AI summary if available
        ai_summary = None
        ai_recommendations = []
        if self._anthropic_client:
            ai_summary = await self._generate_style_summary(analysis_input)
            ai_recommendations = await self._generate_style_recommendations(
                analysis_input, archetype_analysis["primary"]
            )

        return StyleProfile(
            client_id=analysis_input.client_id,
            primary_archetype=archetype_analysis["primary"],
            secondary_archetypes=archetype_analysis["secondary"],
            archetype_confidence=archetype_analysis["confidence"],
            color_family=color_analysis["family"],
            preferred_colors=color_analysis["preferred"],
            avoided_colors=color_analysis["avoided"],
            color_confidence=color_analysis["confidence"],
            preferred_materials=material_prefs["preferred"],
            avoided_materials=material_prefs["avoided"],
            brand_affinities=brand_affinities,
            ai_style_summary=ai_summary,
            ai_recommendations=ai_recommendations,
        )

    async def compare_style_profiles(
        self,
        profile1: StyleProfile,
        profile2: StyleProfile,
    ) -> dict[str, Any]:
        """
        Compare two style profiles for similarity.

        Useful for finding similar clients or gift recommendations.
        """
        similarity_score = 0.0
        matching_traits = []
        differing_traits = []

        # Compare archetypes
        if profile1.primary_archetype == profile2.primary_archetype:
            similarity_score += 30
            matching_traits.append("Primary style archetype")
        elif profile1.primary_archetype in profile2.secondary_archetypes:
            similarity_score += 15
            matching_traits.append("Related style archetype")
        else:
            differing_traits.append("Style archetype")

        # Compare color preferences
        if profile1.color_family == profile2.color_family:
            similarity_score += 20
            matching_traits.append("Color family")

        # Compare preferred colors
        common_colors = set(profile1.preferred_colors) & set(profile2.preferred_colors)
        if common_colors:
            similarity_score += min(20, len(common_colors) * 5)
            matching_traits.append(f"Preferred colors: {', '.join(common_colors)}")

        # Compare materials
        common_materials = set(profile1.preferred_materials) & set(
            profile2.preferred_materials
        )
        if common_materials:
            similarity_score += min(15, len(common_materials) * 5)
            matching_traits.append(f"Preferred materials: {', '.join(common_materials)}")

        # Compare brand affinities
        common_brands = set(profile1.brand_affinities.keys()) & set(
            profile2.brand_affinities.keys()
        )
        if common_brands:
            similarity_score += min(15, len(common_brands) * 3)

        return {
            "similarity_score": min(100, similarity_score),
            "matching_traits": matching_traits,
            "differing_traits": differing_traits,
            "recommendation": self._get_similarity_recommendation(similarity_score),
        }

    async def suggest_style_evolution(
        self,
        current_profile: StyleProfile,
        target_direction: str | None = None,
    ) -> dict[str, Any]:
        """
        Suggest ways a client could evolve their style.

        Args:
            current_profile: Current style profile
            target_direction: Optional direction to evolve toward

        Returns:
            Evolution suggestions
        """
        suggestions = {
            "current_style": current_profile.primary_archetype.value,
            "evolution_paths": [],
            "specific_recommendations": [],
        }

        # Define natural evolution paths
        evolution_map = {
            StyleArchetype.CLASSIC_ELEGANCE: [
                StyleArchetype.QUIET_LUXURY,
                StyleArchetype.MODERN_MINIMALIST,
            ],
            StyleArchetype.MODERN_MINIMALIST: [
                StyleArchetype.QUIET_LUXURY,
                StyleArchetype.EDGY_AVANT_GARDE,
            ],
            StyleArchetype.QUIET_LUXURY: [
                StyleArchetype.CLASSIC_ELEGANCE,
                StyleArchetype.MODERN_MINIMALIST,
            ],
            StyleArchetype.BOLD_STATEMENT: [
                StyleArchetype.MAXIMALIST,
                StyleArchetype.POWER_DRESSING,
            ],
        }

        possible_evolutions = evolution_map.get(
            current_profile.primary_archetype,
            [StyleArchetype.QUIET_LUXURY],
        )

        for evolution in possible_evolutions:
            suggestions["evolution_paths"].append({
                "target_style": evolution.value,
                "transition_pieces": self._get_transition_pieces(
                    current_profile.primary_archetype,
                    evolution,
                ),
                "key_brands": self._get_brands_for_archetype(evolution),
            })

        return suggestions

    async def analyze_wardrobe_gaps(
        self,
        analysis_input: StyleAnalysisInput,
        lifestyle_needs: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Identify gaps in client's wardrobe.

        Args:
            analysis_input: Client data including purchases
            lifestyle_needs: Specific lifestyle/event needs

        Returns:
            List of wardrobe gaps with recommendations
        """
        gaps = []

        # Analyze category coverage
        purchased_categories = {p.category for p in analysis_input.purchases}
        essential_categories = {
            "bag", "shoes", "outerwear", "accessories", "small_leather_goods"
        }
        missing_categories = essential_categories - purchased_categories

        for category in missing_categories:
            gaps.append({
                "type": "category_gap",
                "category": category,
                "priority": "high" if category in {"bag", "shoes"} else "medium",
                "suggestion": f"Consider adding a signature {category} piece",
            })

        # Analyze color coverage
        purchased_colors = {
            p.color for p in analysis_input.purchases if p.color
        }
        if len(purchased_colors) < 3:
            gaps.append({
                "type": "color_variety",
                "priority": "low",
                "suggestion": "Consider expanding color palette",
            })

        # Analyze occasion coverage if lifestyle data available
        if lifestyle_needs:
            for occasion in lifestyle_needs:
                if not self._has_items_for_occasion(
                    analysis_input.purchases, occasion
                ):
                    gaps.append({
                        "type": "occasion_gap",
                        "occasion": occasion,
                        "priority": "medium",
                        "suggestion": f"No items suitable for {occasion}",
                    })

        return gaps

    # Private helper methods

    async def _analyze_color_preferences(
        self,
        analysis_input: StyleAnalysisInput,
    ) -> dict[str, Any]:
        """Analyze color preferences from purchase and browsing data."""
        color_counts: dict[str, int] = {}

        for purchase in analysis_input.purchases:
            if purchase.color:
                # Weight by purchase (not returns)
                weight = 2 if purchase.return_status != "returned" else -1
                color_counts[purchase.color] = color_counts.get(purchase.color, 0) + weight

        # Determine color family
        neutrals = {"black", "white", "grey", "gray", "beige", "cream", "navy"}
        earth_tones = {"brown", "tan", "olive", "khaki", "camel"}

        neutral_count = sum(
            color_counts.get(c, 0) for c in neutrals
        )
        earth_count = sum(color_counts.get(c, 0) for c in earth_tones)

        if neutral_count > earth_count:
            color_family = ColorFamily.NEUTRALS
        else:
            color_family = ColorFamily.EARTH_TONES

        # Get top preferred colors
        sorted_colors = sorted(color_counts.items(), key=lambda x: x[1], reverse=True)
        preferred = [c for c, count in sorted_colors[:5] if count > 0]
        avoided = [c for c, count in sorted_colors if count < 0]

        return {
            "family": color_family,
            "preferred": preferred,
            "avoided": avoided,
            "confidence": min(1.0, len(analysis_input.purchases) / 10),
        }

    async def _determine_style_archetype(
        self,
        analysis_input: StyleAnalysisInput,
    ) -> dict[str, Any]:
        """Determine style archetype from purchase patterns."""
        # Simple heuristic analysis
        brand_signals = {
            "hermes": StyleArchetype.CLASSIC_ELEGANCE,
            "bottega": StyleArchetype.QUIET_LUXURY,
            "celine": StyleArchetype.MODERN_MINIMALIST,
            "the_row": StyleArchetype.QUIET_LUXURY,
            "balenciaga": StyleArchetype.EDGY_AVANT_GARDE,
            "gucci": StyleArchetype.MAXIMALIST,
            "chanel": StyleArchetype.CLASSIC_ELEGANCE,
        }

        archetype_scores: dict[StyleArchetype, float] = {
            archetype: 0 for archetype in StyleArchetype
        }

        for purchase in analysis_input.purchases:
            brand_lower = purchase.brand_name.lower()
            for brand_key, archetype in brand_signals.items():
                if brand_key in brand_lower:
                    archetype_scores[archetype] += 1

        # Add explicit preferences
        if "style" in analysis_input.explicit_preferences:
            explicit_style = analysis_input.explicit_preferences["style"]
            if explicit_style in [a.value for a in StyleArchetype]:
                archetype_scores[StyleArchetype(explicit_style)] += 3

        # Determine top archetypes
        sorted_archetypes = sorted(
            archetype_scores.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        primary = sorted_archetypes[0][0] if sorted_archetypes[0][1] > 0 else StyleArchetype.QUIET_LUXURY
        secondary = [a for a, s in sorted_archetypes[1:3] if s > 0]

        return {
            "primary": primary,
            "secondary": secondary,
            "confidence": min(1.0, sorted_archetypes[0][1] / 5) if sorted_archetypes else 0.5,
        }

    def _analyze_material_preferences(
        self,
        analysis_input: StyleAnalysisInput,
    ) -> dict[str, list[str]]:
        """Analyze material preferences."""
        material_counts: dict[str, int] = {}

        for purchase in analysis_input.purchases:
            if purchase.material:
                weight = 1 if purchase.return_status != "returned" else -1
                material_counts[purchase.material] = (
                    material_counts.get(purchase.material, 0) + weight
                )

        sorted_materials = sorted(
            material_counts.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        return {
            "preferred": [m for m, c in sorted_materials[:3] if c > 0],
            "avoided": [m for m, c in sorted_materials if c < 0],
        }

    def _calculate_brand_affinities(
        self,
        analysis_input: StyleAnalysisInput,
    ) -> dict[str, float]:
        """Calculate brand affinity scores."""
        brand_scores: dict[str, float] = {}

        for purchase in analysis_input.purchases:
            brand = purchase.brand_name
            if brand not in brand_scores:
                brand_scores[brand] = 0

            # Weight by value and satisfaction
            value_weight = min(2.0, purchase.price / 5000)
            satisfaction_weight = 1.0 if purchase.return_status != "returned" else -0.5
            rating_weight = (purchase.rating or 4) / 5

            brand_scores[brand] += value_weight * satisfaction_weight * rating_weight

        # Normalize to 0-1
        if brand_scores:
            max_score = max(brand_scores.values())
            if max_score > 0:
                brand_scores = {
                    brand: score / max_score
                    for brand, score in brand_scores.items()
                }

        return brand_scores

    async def _generate_style_summary(
        self,
        analysis_input: StyleAnalysisInput,
    ) -> str | None:
        """Generate AI-powered style summary."""
        if not self._anthropic_client:
            return None

        try:
            purchases_text = "\n".join([
                f"- {p.product_name} by {p.brand_name} ({p.category})"
                for p in analysis_input.purchases[:20]
            ])

            prompt = f"""
            Analyze this luxury client's purchase history and provide a brief
            (2-3 sentence) style summary. Focus on their aesthetic preferences
            and what makes their style distinctive.

            Recent Purchases:
            {purchases_text}

            Lifestyle interests: {analysis_input.lifestyle_data.get('interests', [])}

            Provide a warm, professional summary suitable for a personal stylist.
            """

            response = await self._anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}],
            )

            return response.content[0].text

        except Exception as e:
            logger.error("style_summary_generation_failed", error=str(e))
            return None

    async def _generate_style_recommendations(
        self,
        analysis_input: StyleAnalysisInput,
        archetype: StyleArchetype,
    ) -> list[str]:
        """Generate AI-powered style recommendations."""
        if not self._anthropic_client:
            return []

        try:
            prompt = f"""
            Based on this client's {archetype.value} style archetype,
            suggest 3 specific luxury pieces that would enhance their wardrobe.

            Focus on:
            - Timeless investment pieces
            - Items from luxury brands (Hermès, Bottega Veneta, Chanel, etc.)
            - Pieces that complement their existing collection

            Return only the 3 suggestions, one per line.
            """

            response = await self._anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}],
            )

            suggestions = response.content[0].text.strip().split("\n")
            return [s.strip() for s in suggestions if s.strip()][:3]

        except Exception as e:
            logger.error("recommendations_generation_failed", error=str(e))
            return []

    def _get_similarity_recommendation(self, score: float) -> str:
        """Get recommendation based on similarity score."""
        if score >= 80:
            return "Highly similar styles - great for gift recommendations"
        elif score >= 60:
            return "Moderately similar - some overlap in preferences"
        elif score >= 40:
            return "Some similarities - different primary aesthetics"
        else:
            return "Different style profiles"

    def _get_transition_pieces(
        self,
        from_style: StyleArchetype,
        to_style: StyleArchetype,
    ) -> list[str]:
        """Get pieces that bridge two styles."""
        transitions = {
            (StyleArchetype.CLASSIC_ELEGANCE, StyleArchetype.QUIET_LUXURY): [
                "Bottega Veneta Jodie bag",
                "The Row cashmere coat",
                "Loro Piana loafers",
            ],
            (StyleArchetype.MODERN_MINIMALIST, StyleArchetype.QUIET_LUXURY): [
                "Hermès Constance wallet",
                "Céline Triomphe bag",
                "Max Mara camel coat",
            ],
        }
        return transitions.get((from_style, to_style), ["Classic leather accessories"])

    def _get_brands_for_archetype(self, archetype: StyleArchetype) -> list[str]:
        """Get recommended brands for a style archetype."""
        brand_map = {
            StyleArchetype.CLASSIC_ELEGANCE: ["Hermès", "Chanel", "Dior"],
            StyleArchetype.QUIET_LUXURY: ["Bottega Veneta", "The Row", "Loro Piana"],
            StyleArchetype.MODERN_MINIMALIST: ["Céline", "Jil Sander", "Totême"],
            StyleArchetype.EDGY_AVANT_GARDE: ["Balenciaga", "Maison Margiela", "Rick Owens"],
        }
        return brand_map.get(archetype, ["Hermès", "Bottega Veneta"])

    def _has_items_for_occasion(
        self,
        purchases: list[PurchaseForAnalysis],
        occasion: str,
    ) -> bool:
        """Check if client has items suitable for an occasion."""
        occasion_categories = {
            "formal_dinner": ["evening_bag", "jewelry", "heels"],
            "business": ["structured_bag", "pumps", "watch"],
            "casual": ["tote", "sneakers", "sunglasses"],
            "travel": ["carry_on", "comfortable_shoes", "scarf"],
        }
        required = set(occasion_categories.get(occasion, []))
        owned = {p.category for p in purchases}
        return bool(required & owned)
