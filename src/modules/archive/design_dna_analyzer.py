"""
Design DNA analyzer for heritage archive.

Uses AI to analyze and preserve design signatures,
enabling pattern recognition and trend forecasting.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class DesignElementCategory(str, Enum):
    """Categories of design elements."""

    HARDWARE = "hardware"
    STITCHING = "stitching"
    PATTERN = "pattern"
    CLOSURE = "closure"
    HANDLE = "handle"
    SILHOUETTE = "silhouette"
    DETAIL = "detail"
    TEXTURE = "texture"
    EMBELLISHMENT = "embellishment"


class TrendDirection(str, Enum):
    """Trend direction indicators."""

    EMERGING = "emerging"
    GROWING = "growing"
    STABLE = "stable"
    DECLINING = "declining"
    CYCLICAL = "cyclical"


class DesignSignature(BaseModel):
    """Identified design signature/element."""

    element_id: str
    name: str
    category: DesignElementCategory
    description: str
    confidence: float  # 0-1
    visual_features: dict[str, Any] = {}
    related_elements: list[str] = []
    first_appearance_year: int | None = None


class DesignDNAProfile(BaseModel):
    """Complete design DNA profile for a brand or product."""

    brand_id: str
    analyzed_at: datetime
    total_items_analyzed: int

    # Core design signatures
    primary_signatures: list[DesignSignature]
    secondary_signatures: list[DesignSignature]

    # Color DNA
    signature_colors: list[str]
    color_usage_patterns: dict[str, float]

    # Material DNA
    signature_materials: list[str]
    material_evolution: dict[str, list[str]]  # era -> materials

    # Style evolution
    style_timeline: list[dict[str, Any]]
    current_direction: str

    # Insights
    ai_summary: str | None = None
    differentiators: list[str] = []


@dataclass
class ArchiveItemForAnalysis:
    """Archive item data for DNA analysis."""

    item_id: str
    title: str
    year: int | None = None
    designer: str | None = None
    materials: list[str] = field(default_factory=list)
    colors: list[str] = field(default_factory=list)
    techniques: list[str] = field(default_factory=list)
    design_elements: list[str] = field(default_factory=list)
    image_urls: list[str] = field(default_factory=list)


class TrendForecast(BaseModel):
    """Trend forecast based on archive analysis."""

    element_name: str
    category: DesignElementCategory
    direction: TrendDirection
    confidence: float
    supporting_data: dict[str, Any]
    forecast_period: str  # e.g., "2024-2025"
    recommendation: str


class DesignDNAAnalyzer:
    """
    AI-powered design DNA analysis service.

    Analyzes archive items to identify and track
    signature design elements and trends.
    """

    def __init__(self) -> None:
        self._anthropic_client = None
        self._vision_enabled = False
        logger.info("design_dna_analyzer_initialized")

    async def initialize(self) -> None:
        """Initialize AI services."""
        if not settings.enable_heritage_archive:
            return

        try:
            from anthropic import AsyncAnthropic

            self._anthropic_client = AsyncAnthropic(
                api_key=settings.anthropic_api_key.get_secret_value()
            )
            self._vision_enabled = True

        except ImportError:
            logger.warning("anthropic_not_installed")
        except Exception as e:
            logger.error("design_dna_init_failed", error=str(e))

    async def analyze_brand_dna(
        self,
        brand_id: str,
        archive_items: list[ArchiveItemForAnalysis],
        focus_elements: list[str] | None = None,
    ) -> DesignDNAProfile:
        """
        Perform comprehensive DNA analysis for a brand.

        Args:
            brand_id: Brand to analyze
            archive_items: Archive items to include in analysis
            focus_elements: Specific elements to focus on

        Returns:
            Complete DesignDNAProfile
        """
        logger.info(
            "analyzing_brand_dna",
            brand_id=brand_id,
            item_count=len(archive_items),
        )

        # Extract design elements
        primary_signatures = await self._identify_primary_signatures(archive_items)
        secondary_signatures = await self._identify_secondary_signatures(archive_items)

        # Analyze color DNA
        color_analysis = self._analyze_color_dna(archive_items)

        # Analyze material DNA
        material_analysis = self._analyze_material_dna(archive_items)

        # Build style timeline
        style_timeline = self._build_style_timeline(archive_items)

        # Generate AI summary
        ai_summary = None
        if self._anthropic_client:
            ai_summary = await self._generate_dna_summary(
                brand_id=brand_id,
                primary_signatures=primary_signatures,
                color_analysis=color_analysis,
                material_analysis=material_analysis,
            )

        # Identify differentiators
        differentiators = await self._identify_differentiators(
            primary_signatures, secondary_signatures
        )

        return DesignDNAProfile(
            brand_id=brand_id,
            analyzed_at=datetime.now(),
            total_items_analyzed=len(archive_items),
            primary_signatures=primary_signatures,
            secondary_signatures=secondary_signatures,
            signature_colors=color_analysis["signature_colors"],
            color_usage_patterns=color_analysis["usage_patterns"],
            signature_materials=material_analysis["signature_materials"],
            material_evolution=material_analysis["evolution"],
            style_timeline=style_timeline,
            current_direction=self._determine_current_direction(style_timeline),
            ai_summary=ai_summary,
            differentiators=differentiators,
        )

    async def analyze_single_item(
        self,
        item: ArchiveItemForAnalysis,
    ) -> list[DesignSignature]:
        """
        Analyze a single archive item for design elements.

        Args:
            item: Archive item to analyze

        Returns:
            List of identified design signatures
        """
        signatures = []

        # Use existing design elements if tagged
        for element_name in item.design_elements:
            signatures.append(
                DesignSignature(
                    element_id=f"elem_{element_name.lower().replace(' ', '_')}",
                    name=element_name,
                    category=self._categorize_element(element_name),
                    description=f"Design element: {element_name}",
                    confidence=1.0,  # High confidence for tagged elements
                    first_appearance_year=item.year,
                )
            )

        # Infer elements from techniques
        for technique in item.techniques:
            signatures.append(
                DesignSignature(
                    element_id=f"tech_{technique.lower().replace(' ', '_')}",
                    name=technique,
                    category=self._categorize_technique(technique),
                    description=f"Craftsmanship technique: {technique}",
                    confidence=0.9,
                    first_appearance_year=item.year,
                )
            )

        # AI-based visual analysis if images available
        if item.image_urls and self._anthropic_client and self._vision_enabled:
            visual_signatures = await self._analyze_item_visually(item)
            signatures.extend(visual_signatures)

        return signatures

    async def forecast_trends(
        self,
        brand_id: str,
        archive_items: list[ArchiveItemForAnalysis],
        forecast_period: str = "2024-2025",
    ) -> list[TrendForecast]:
        """
        Generate trend forecasts based on archive analysis.

        Uses historical patterns to predict future trends.

        Args:
            brand_id: Brand for forecasting
            archive_items: Historical items to analyze
            forecast_period: Period to forecast for

        Returns:
            List of trend forecasts
        """
        logger.info(
            "forecasting_trends",
            brand_id=brand_id,
            forecast_period=forecast_period,
        )

        forecasts = []

        # Analyze element frequency over time
        element_timeline = self._build_element_timeline(archive_items)

        for element_name, occurrences in element_timeline.items():
            if len(occurrences) < 2:
                continue

            # Analyze trend direction
            direction = self._analyze_trend_direction(occurrences)

            if direction != TrendDirection.STABLE:
                forecasts.append(
                    TrendForecast(
                        element_name=element_name,
                        category=self._categorize_element(element_name),
                        direction=direction,
                        confidence=min(0.9, len(occurrences) / 10),
                        supporting_data={
                            "occurrences": len(occurrences),
                            "first_seen": min(occurrences),
                            "last_seen": max(occurrences),
                        },
                        forecast_period=forecast_period,
                        recommendation=self._get_trend_recommendation(
                            element_name, direction
                        ),
                    )
                )

        # Sort by confidence
        forecasts.sort(key=lambda f: f.confidence, reverse=True)

        return forecasts[:10]  # Return top 10 forecasts

    async def compare_eras(
        self,
        archive_items: list[ArchiveItemForAnalysis],
        era1: tuple[int, int],
        era2: tuple[int, int],
    ) -> dict[str, Any]:
        """
        Compare design DNA between two eras.

        Args:
            archive_items: All archive items
            era1: First era (start_year, end_year)
            era2: Second era (start_year, end_year)

        Returns:
            Comparison analysis
        """
        era1_items = [
            item for item in archive_items
            if item.year and era1[0] <= item.year <= era1[1]
        ]
        era2_items = [
            item for item in archive_items
            if item.year and era2[0] <= item.year <= era2[1]
        ]

        era1_elements = set()
        era2_elements = set()

        for item in era1_items:
            era1_elements.update(item.design_elements)
        for item in era2_items:
            era2_elements.update(item.design_elements)

        return {
            "era1": {
                "period": f"{era1[0]}-{era1[1]}",
                "item_count": len(era1_items),
                "unique_elements": list(era1_elements),
            },
            "era2": {
                "period": f"{era2[0]}-{era2[1]}",
                "item_count": len(era2_items),
                "unique_elements": list(era2_elements),
            },
            "comparison": {
                "continuous_elements": list(era1_elements & era2_elements),
                "discontinued_elements": list(era1_elements - era2_elements),
                "new_elements": list(era2_elements - era1_elements),
            },
        }

    async def find_design_influences(
        self,
        item: ArchiveItemForAnalysis,
        archive_items: list[ArchiveItemForAnalysis],
    ) -> list[dict[str, Any]]:
        """
        Find items that may have influenced a design.

        Looks for earlier items with similar elements.
        """
        if not item.year:
            return []

        influences = []
        item_elements = set(item.design_elements)

        for archive_item in archive_items:
            if archive_item.item_id == item.item_id:
                continue
            if not archive_item.year or archive_item.year >= item.year:
                continue

            archive_elements = set(archive_item.design_elements)
            common_elements = item_elements & archive_elements

            if common_elements:
                influences.append({
                    "item_id": archive_item.item_id,
                    "title": archive_item.title,
                    "year": archive_item.year,
                    "common_elements": list(common_elements),
                    "influence_score": len(common_elements) / max(
                        len(item_elements), 1
                    ),
                })

        # Sort by influence score and recency
        influences.sort(
            key=lambda x: (x["influence_score"], x["year"]),
            reverse=True,
        )

        return influences[:5]

    # Private helper methods

    async def _identify_primary_signatures(
        self,
        items: list[ArchiveItemForAnalysis],
    ) -> list[DesignSignature]:
        """Identify primary design signatures from items."""
        element_counts: dict[str, int] = {}
        element_years: dict[str, list[int]] = {}

        for item in items:
            for element in item.design_elements:
                element_counts[element] = element_counts.get(element, 0) + 1
                if item.year:
                    if element not in element_years:
                        element_years[element] = []
                    element_years[element].append(item.year)

        # Primary = appears in 20%+ of items
        threshold = len(items) * 0.2
        primary = []

        for element, count in element_counts.items():
            if count >= threshold:
                years = element_years.get(element, [])
                primary.append(
                    DesignSignature(
                        element_id=f"primary_{element.lower().replace(' ', '_')}",
                        name=element,
                        category=self._categorize_element(element),
                        description=f"Primary design signature appearing in {count} items",
                        confidence=min(1.0, count / len(items)),
                        first_appearance_year=min(years) if years else None,
                    )
                )

        return sorted(primary, key=lambda x: x.confidence, reverse=True)

    async def _identify_secondary_signatures(
        self,
        items: list[ArchiveItemForAnalysis],
    ) -> list[DesignSignature]:
        """Identify secondary design signatures."""
        element_counts: dict[str, int] = {}

        for item in items:
            for element in item.design_elements:
                element_counts[element] = element_counts.get(element, 0) + 1

        # Secondary = 5-20% of items
        lower_threshold = len(items) * 0.05
        upper_threshold = len(items) * 0.2

        secondary = []
        for element, count in element_counts.items():
            if lower_threshold <= count < upper_threshold:
                secondary.append(
                    DesignSignature(
                        element_id=f"secondary_{element.lower().replace(' ', '_')}",
                        name=element,
                        category=self._categorize_element(element),
                        description=f"Secondary design element in {count} items",
                        confidence=count / len(items),
                    )
                )

        return sorted(secondary, key=lambda x: x.confidence, reverse=True)

    def _analyze_color_dna(
        self,
        items: list[ArchiveItemForAnalysis],
    ) -> dict[str, Any]:
        """Analyze color usage patterns."""
        color_counts: dict[str, int] = {}

        for item in items:
            for color in item.colors:
                color_counts[color] = color_counts.get(color, 0) + 1

        total = sum(color_counts.values()) or 1
        usage_patterns = {
            color: count / total
            for color, count in color_counts.items()
        }

        # Signature colors = top 5 by usage
        sorted_colors = sorted(
            color_counts.items(),
            key=lambda x: x[1],
            reverse=True,
        )
        signature_colors = [c for c, _ in sorted_colors[:5]]

        return {
            "signature_colors": signature_colors,
            "usage_patterns": usage_patterns,
        }

    def _analyze_material_dna(
        self,
        items: list[ArchiveItemForAnalysis],
    ) -> dict[str, Any]:
        """Analyze material usage and evolution."""
        material_counts: dict[str, int] = {}
        material_by_decade: dict[str, list[str]] = {}

        for item in items:
            for material in item.materials:
                material_counts[material] = material_counts.get(material, 0) + 1

                if item.year:
                    decade = f"{(item.year // 10) * 10}s"
                    if decade not in material_by_decade:
                        material_by_decade[decade] = []
                    if material not in material_by_decade[decade]:
                        material_by_decade[decade].append(material)

        sorted_materials = sorted(
            material_counts.items(),
            key=lambda x: x[1],
            reverse=True,
        )
        signature_materials = [m for m, _ in sorted_materials[:5]]

        return {
            "signature_materials": signature_materials,
            "evolution": material_by_decade,
        }

    def _build_style_timeline(
        self,
        items: list[ArchiveItemForAnalysis],
    ) -> list[dict[str, Any]]:
        """Build a timeline of style evolution."""
        timeline: dict[str, list[ArchiveItemForAnalysis]] = {}

        for item in items:
            if item.year:
                decade = f"{(item.year // 10) * 10}s"
                if decade not in timeline:
                    timeline[decade] = []
                timeline[decade].append(item)

        result = []
        for decade in sorted(timeline.keys()):
            decade_items = timeline[decade]
            dominant_elements = self._get_dominant_elements(decade_items)
            dominant_colors = self._get_dominant_colors(decade_items)

            result.append({
                "period": decade,
                "item_count": len(decade_items),
                "dominant_elements": dominant_elements[:3],
                "dominant_colors": dominant_colors[:3],
                "key_designers": list({
                    item.designer for item in decade_items if item.designer
                }),
            })

        return result

    def _get_dominant_elements(
        self,
        items: list[ArchiveItemForAnalysis],
    ) -> list[str]:
        """Get dominant design elements from items."""
        counts: dict[str, int] = {}
        for item in items:
            for element in item.design_elements:
                counts[element] = counts.get(element, 0) + 1
        return [e for e, _ in sorted(counts.items(), key=lambda x: x[1], reverse=True)]

    def _get_dominant_colors(
        self,
        items: list[ArchiveItemForAnalysis],
    ) -> list[str]:
        """Get dominant colors from items."""
        counts: dict[str, int] = {}
        for item in items:
            for color in item.colors:
                counts[color] = counts.get(color, 0) + 1
        return [c for c, _ in sorted(counts.items(), key=lambda x: x[1], reverse=True)]

    def _determine_current_direction(
        self,
        timeline: list[dict[str, Any]],
    ) -> str:
        """Determine current style direction."""
        if len(timeline) < 2:
            return "establishing"

        recent = timeline[-1]
        previous = timeline[-2]

        recent_elements = set(recent.get("dominant_elements", []))
        previous_elements = set(previous.get("dominant_elements", []))

        if recent_elements == previous_elements:
            return "consistent"
        elif len(recent_elements - previous_elements) > len(recent_elements & previous_elements):
            return "evolving"
        else:
            return "refining"

    async def _generate_dna_summary(
        self,
        brand_id: str,
        primary_signatures: list[DesignSignature],
        color_analysis: dict[str, Any],
        material_analysis: dict[str, Any],
    ) -> str | None:
        """Generate AI summary of brand DNA."""
        if not self._anthropic_client:
            return None

        try:
            primary_elements = [s.name for s in primary_signatures[:5]]
            colors = color_analysis.get("signature_colors", [])[:5]
            materials = material_analysis.get("signature_materials", [])[:5]

            prompt = f"""
            Analyze this luxury brand's design DNA and provide a concise summary (2-3 sentences).

            Primary Design Elements: {', '.join(primary_elements)}
            Signature Colors: {', '.join(colors)}
            Signature Materials: {', '.join(materials)}

            Focus on what makes this brand distinctive and their design philosophy.
            Be specific and insightful, suitable for a brand heritage document.
            """

            response = await self._anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}],
            )

            return response.content[0].text

        except Exception as e:
            logger.error("dna_summary_generation_failed", error=str(e))
            return None

    async def _identify_differentiators(
        self,
        primary: list[DesignSignature],
        secondary: list[DesignSignature],
    ) -> list[str]:
        """Identify key differentiators."""
        differentiators = []

        # Most confident primary signatures
        for sig in primary[:3]:
            if sig.confidence > 0.5:
                differentiators.append(
                    f"{sig.name} ({sig.category.value})"
                )

        return differentiators

    def _build_element_timeline(
        self,
        items: list[ArchiveItemForAnalysis],
    ) -> dict[str, list[int]]:
        """Build timeline of element occurrences."""
        timeline: dict[str, list[int]] = {}

        for item in items:
            if not item.year:
                continue
            for element in item.design_elements:
                if element not in timeline:
                    timeline[element] = []
                timeline[element].append(item.year)

        return timeline

    def _analyze_trend_direction(
        self,
        occurrences: list[int],
    ) -> TrendDirection:
        """Analyze trend direction from occurrence timeline."""
        if len(occurrences) < 2:
            return TrendDirection.STABLE

        sorted_years = sorted(occurrences)
        recent_years = sorted_years[-3:] if len(sorted_years) >= 3 else sorted_years
        older_years = sorted_years[:-3] if len(sorted_years) >= 3 else []

        current_year = datetime.now().year

        # Check if appearing recently
        if max(recent_years) >= current_year - 5:
            if len(older_years) == 0:
                return TrendDirection.EMERGING
            else:
                return TrendDirection.GROWING

        # Check for cyclical patterns
        gaps = [sorted_years[i+1] - sorted_years[i] for i in range(len(sorted_years)-1)]
        if gaps and len(set(round(g/10)*10 for g in gaps)) <= 2:
            return TrendDirection.CYCLICAL

        return TrendDirection.DECLINING

    def _get_trend_recommendation(
        self,
        element: str,
        direction: TrendDirection,
    ) -> str:
        """Get recommendation based on trend direction."""
        recommendations = {
            TrendDirection.EMERGING: f"Consider featuring {element} in upcoming collections",
            TrendDirection.GROWING: f"{element} is gaining momentum - good for core pieces",
            TrendDirection.CYCLICAL: f"{element} appears cyclically - timing for revival",
            TrendDirection.DECLINING: f"{element} may be ready for reimagining",
        }
        return recommendations.get(direction, "Monitor for developments")

    def _categorize_element(self, element: str) -> DesignElementCategory:
        """Categorize a design element."""
        element_lower = element.lower()

        hardware_keywords = ["buckle", "lock", "clasp", "chain", "stud", "rivet"]
        stitch_keywords = ["stitch", "seam", "topstitch", "saddle"]
        pattern_keywords = ["print", "pattern", "monogram", "logo", "intrecciato"]

        if any(kw in element_lower for kw in hardware_keywords):
            return DesignElementCategory.HARDWARE
        elif any(kw in element_lower for kw in stitch_keywords):
            return DesignElementCategory.STITCHING
        elif any(kw in element_lower for kw in pattern_keywords):
            return DesignElementCategory.PATTERN
        else:
            return DesignElementCategory.DETAIL

    def _categorize_technique(self, technique: str) -> DesignElementCategory:
        """Categorize a craftsmanship technique."""
        technique_lower = technique.lower()

        if "stitch" in technique_lower or "sew" in technique_lower:
            return DesignElementCategory.STITCHING
        elif "weav" in technique_lower or "braid" in technique_lower:
            return DesignElementCategory.TEXTURE
        else:
            return DesignElementCategory.DETAIL

    async def _analyze_item_visually(
        self,
        item: ArchiveItemForAnalysis,
    ) -> list[DesignSignature]:
        """Analyze item visually using AI vision."""
        # Placeholder - in production would use Claude's vision capabilities
        return []
