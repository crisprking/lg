"""
Prompting utilities for AI-powered features.

This module provides templates and utilities for constructing
optimal prompts for Claude and other AI models used throughout
the Atelier Intelligence platform.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class PromptTemplate(str, Enum):
    """Pre-defined prompt templates for common use cases."""

    # Clienteling prompts
    STYLE_ANALYSIS = "style_analysis"
    OUTFIT_RECOMMENDATION = "outfit_recommendation"
    CLIENT_SUMMARY = "client_summary"
    OUTREACH_MESSAGE = "outreach_message"

    # Archive prompts
    DESIGN_DNA_ANALYSIS = "design_dna_analysis"
    ITEM_DESCRIPTION = "item_description"
    ERA_COMPARISON = "era_comparison"
    TREND_FORECAST = "trend_forecast"

    # Product prompts
    PRODUCT_DESCRIPTION = "product_description"
    AUTHENTICITY_EXPLANATION = "authenticity_explanation"

    # General
    SUMMARIZATION = "summarization"
    TRANSLATION = "translation"


@dataclass
class PromptContext:
    """Context for prompt construction."""

    # Core context
    brand_name: str | None = None
    brand_values: list[str] = field(default_factory=list)
    tone: str = "professional"  # professional, warm, formal, casual

    # Client context
    client_name: str | None = None
    client_tier: str | None = None
    client_preferences: dict[str, Any] = field(default_factory=dict)

    # Language and formatting
    language: str = "en"
    max_length: int | None = None
    format_style: str = "paragraph"  # paragraph, bullet, structured

    # Additional context
    additional_context: dict[str, Any] = field(default_factory=dict)


class PromptBuilder:
    """
    Builder for constructing optimized prompts.

    Provides structured prompt construction with best practices
    for luxury fashion AI applications.
    """

    def __init__(self, context: PromptContext | None = None) -> None:
        self.context = context or PromptContext()
        self._parts: list[str] = []
        self._examples: list[dict[str, str]] = []

    def with_context(self, context: PromptContext) -> "PromptBuilder":
        """Set the prompt context."""
        self.context = context
        return self

    def add_system_instruction(self, instruction: str) -> "PromptBuilder":
        """Add a system-level instruction."""
        self._parts.append(f"[System] {instruction}")
        return self

    def add_role(self, role: str) -> "PromptBuilder":
        """Define the AI's role."""
        self._parts.append(f"You are {role}.")
        return self

    def add_task(self, task: str) -> "PromptBuilder":
        """Define the main task."""
        self._parts.append(f"\nTask: {task}")
        return self

    def add_context(self, context: str) -> "PromptBuilder":
        """Add contextual information."""
        self._parts.append(f"\nContext:\n{context}")
        return self

    def add_constraints(self, constraints: list[str]) -> "PromptBuilder":
        """Add constraints for the output."""
        constraints_text = "\n".join(f"- {c}" for c in constraints)
        self._parts.append(f"\nConstraints:\n{constraints_text}")
        return self

    def add_output_format(self, format_description: str) -> "PromptBuilder":
        """Specify the expected output format."""
        self._parts.append(f"\nOutput Format:\n{format_description}")
        return self

    def add_example(
        self,
        input_example: str,
        output_example: str,
    ) -> "PromptBuilder":
        """Add an input/output example."""
        self._examples.append({
            "input": input_example,
            "output": output_example,
        })
        return self

    def add_brand_context(self) -> "PromptBuilder":
        """Add brand context from the builder context."""
        if self.context.brand_name:
            brand_info = f"Brand: {self.context.brand_name}"
            if self.context.brand_values:
                brand_info += f"\nValues: {', '.join(self.context.brand_values)}"
            self._parts.append(f"\n{brand_info}")
        return self

    def add_tone_instruction(self) -> "PromptBuilder":
        """Add tone instruction based on context."""
        tone_instructions = {
            "professional": "Maintain a professional, polished tone appropriate for luxury clientele.",
            "warm": "Use a warm, personable tone while maintaining sophistication.",
            "formal": "Use formal language befitting high-end luxury communication.",
            "casual": "Use a relaxed but refined tone for informal client interactions.",
        }
        instruction = tone_instructions.get(
            self.context.tone,
            tone_instructions["professional"],
        )
        self._parts.append(f"\nTone: {instruction}")
        return self

    def build(self) -> str:
        """Build the final prompt string."""
        prompt_parts = self._parts.copy()

        # Add examples if present
        if self._examples:
            examples_text = "\nExamples:\n"
            for i, ex in enumerate(self._examples, 1):
                examples_text += f"\nExample {i}:\n"
                examples_text += f"Input: {ex['input']}\n"
                examples_text += f"Output: {ex['output']}\n"
            prompt_parts.append(examples_text)

        # Add length constraint if specified
        if self.context.max_length:
            prompt_parts.append(
                f"\nKeep response under {self.context.max_length} words."
            )

        return "\n".join(prompt_parts)


# Pre-built prompt templates

STYLE_ANALYSIS_TEMPLATE = """
You are an expert fashion stylist specializing in ultra-luxury brands.

Analyze this client's purchase history and profile to create a comprehensive style analysis.

Client Profile:
{client_profile}

Purchase History:
{purchase_history}

Lifestyle Interests:
{lifestyle_interests}

Provide:
1. Style Archetype (2-3 words that capture their aesthetic)
2. Key Style Characteristics (3-5 defining traits)
3. Color Palette Preferences
4. Material Preferences
5. Styling Recommendations (3 specific suggestions)
6. Wardrobe Gap Analysis (what's missing)

Be specific and reference luxury brands like Hermès, Bottega Veneta, Chanel.
Maintain a warm but professional tone suitable for a personal stylist report.
"""

OUTFIT_RECOMMENDATION_TEMPLATE = """
You are a personal stylist for ultra-high-net-worth clients of luxury fashion houses.

Create 3 complete outfit recommendations for:

Occasion: {occasion}
Season: {season}
Budget: {budget}

Client Profile:
- Style Archetype: {style_archetype}
- Preferred Colors: {preferred_colors}
- Preferred Materials: {preferred_materials}
- Size: {size}
- Lifestyle: {lifestyle}

For each outfit provide:
1. Outfit Name/Theme
2. Key Pieces (with specific brand suggestions)
3. Accessories (bag, jewelry, shoes)
4. Styling Notes
5. Why it suits this client

Focus on:
- Hermès, Bottega Veneta, Chanel, Dior, The Row, Loro Piana
- Investment pieces with lasting value
- Versatility across occasions
- Cohesive color stories
"""

CLIENT_SUMMARY_TEMPLATE = """
Generate a concise client summary for a personal shopping advisor.

Client Data:
- Name: {client_name}
- Tier: {tier}
- Lifetime Value: {lifetime_value}
- Total Orders: {total_orders}
- Last Purchase: {last_purchase}
- Relationship Health: {relationship_health}

Recent Interactions:
{recent_interactions}

Style Profile:
{style_profile}

Provide a 3-4 sentence summary covering:
1. Client value and importance
2. Style preferences and shopping behavior
3. Current relationship status
4. Key action recommendation

Write in third person, suitable for quick advisor reference.
"""

DESIGN_DNA_ANALYSIS_TEMPLATE = """
You are a fashion historian and archive curator specializing in luxury brand heritage.

Analyze the design DNA of {brand_name} based on these archive items:

{archive_items}

Identify and describe:
1. Signature Design Elements (hardware, stitching, shapes)
2. Recurring Color Themes
3. Material Preferences and Evolution
4. Craftsmanship Techniques
5. Style Evolution Over Decades
6. What Makes This Brand Distinctive

Provide analysis suitable for:
- Brand heritage documentation
- Design team reference
- Marketing narrative development

Be specific, cite examples from the archive, and maintain academic precision.
"""


def get_template(template_type: PromptTemplate) -> str:
    """Get a pre-built prompt template."""
    templates = {
        PromptTemplate.STYLE_ANALYSIS: STYLE_ANALYSIS_TEMPLATE,
        PromptTemplate.OUTFIT_RECOMMENDATION: OUTFIT_RECOMMENDATION_TEMPLATE,
        PromptTemplate.CLIENT_SUMMARY: CLIENT_SUMMARY_TEMPLATE,
        PromptTemplate.DESIGN_DNA_ANALYSIS: DESIGN_DNA_ANALYSIS_TEMPLATE,
    }
    return templates.get(template_type, "")


def format_template(template: str, **kwargs: Any) -> str:
    """Format a template with provided values."""
    try:
        return template.format(**kwargs)
    except KeyError as e:
        raise ValueError(f"Missing template variable: {e}") from e


class LuxuryPromptEnhancer:
    """
    Enhances prompts with luxury-specific context and constraints.

    Ensures AI outputs maintain appropriate tone and quality
    for luxury fashion clientele.
    """

    LUXURY_CONSTRAINTS = [
        "Maintain sophistication appropriate for high-net-worth clientele",
        "Reference only luxury and ultra-luxury brands",
        "Avoid mentioning prices directly unless specifically asked",
        "Use refined, polished language",
        "Focus on quality, craftsmanship, and heritage over trends",
        "Be discreet and professional in all communications",
    ]

    BRAND_VOICE_GUIDES = {
        "hermes": {
            "tone": "understated elegance with heritage focus",
            "values": ["craftsmanship", "quality", "timelessness", "equestrian heritage"],
            "avoid": ["fast fashion", "trends", "discounts"],
        },
        "bottega_veneta": {
            "tone": "modern, quiet luxury",
            "values": ["intrecciato", "discretion", "artisanal craft", "understated"],
            "avoid": ["logos", "obvious branding", "trend-chasing"],
        },
        "chanel": {
            "tone": "classic elegance with Parisian refinement",
            "values": ["tweed", "pearls", "liberation", "timeless chic"],
            "avoid": ["copies", "competing brands", "fast fashion"],
        },
    }

    @classmethod
    def enhance(
        cls,
        prompt: str,
        brand: str | None = None,
        add_constraints: bool = True,
    ) -> str:
        """
        Enhance a prompt with luxury-specific context.

        Args:
            prompt: Base prompt to enhance
            brand: Optional brand for specific voice
            add_constraints: Whether to add luxury constraints

        Returns:
            Enhanced prompt
        """
        enhanced_parts = [prompt]

        if add_constraints:
            constraints_text = "\n\nAdditional Guidelines:\n"
            constraints_text += "\n".join(f"- {c}" for c in cls.LUXURY_CONSTRAINTS)
            enhanced_parts.append(constraints_text)

        if brand and brand.lower() in cls.BRAND_VOICE_GUIDES:
            guide = cls.BRAND_VOICE_GUIDES[brand.lower()]
            brand_text = f"\n\nBrand Voice ({brand}):\n"
            brand_text += f"- Tone: {guide['tone']}\n"
            brand_text += f"- Core Values: {', '.join(guide['values'])}\n"
            brand_text += f"- Avoid: {', '.join(guide['avoid'])}"
            enhanced_parts.append(brand_text)

        return "".join(enhanced_parts)

    @classmethod
    def for_client_communication(
        cls,
        prompt: str,
        client_tier: str,
        communication_type: str,
    ) -> str:
        """
        Enhance prompt for client-facing communication.

        Args:
            prompt: Base prompt
            client_tier: Client tier level
            communication_type: Type of communication (email, sms, etc.)

        Returns:
            Enhanced prompt
        """
        tier_instructions = {
            "ultra_vip": "Use highly personalized, exclusive language. Reference client by name. Emphasize privileged access and special treatment.",
            "vip": "Use personalized language. Emphasize special access and appreciation for their loyalty.",
            "high_value": "Use warm, appreciative language. Reference their valued relationship.",
            "standard": "Use friendly, professional language. Focus on service quality.",
        }

        communication_formats = {
            "email": "Format as a professional email with appropriate greeting and sign-off.",
            "sms": "Keep concise (under 160 chars). Be warm but brief.",
            "whatsapp": "Conversational but professional. May include 1-2 tasteful emojis.",
            "call_script": "Natural conversational flow with key talking points.",
        }

        enhancement = prompt
        enhancement += f"\n\nClient Tier Guidance:\n{tier_instructions.get(client_tier, tier_instructions['standard'])}"
        enhancement += f"\n\nFormat:\n{communication_formats.get(communication_type, communication_formats['email'])}"

        return enhancement
