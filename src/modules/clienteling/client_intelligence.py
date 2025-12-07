"""
Client intelligence service for luxury clienteling.

Provides:
- Client segmentation and scoring
- Behavior prediction
- Relationship health monitoring
- Outreach recommendations
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class ClientSegment(str, Enum):
    """Client segmentation categories."""

    # Value-based segments
    ULTRA_VIP = "ultra_vip"  # Top 1%
    VIP = "vip"  # Top 5%
    HIGH_VALUE = "high_value"  # Top 20%
    DEVELOPING = "developing"  # Growing relationship
    OCCASIONAL = "occasional"  # Infrequent but valuable
    DORMANT = "dormant"  # Previously active, now quiet
    NEW = "new"  # Recently acquired

    # Behavior-based segments
    COLLECTOR = "collector"  # Builds collections
    TRENDSETTER = "trendsetter"  # Early adopter
    CLASSIC = "classic"  # Timeless pieces
    GIFTER = "gifter"  # Primarily gift purchases
    INVESTMENT = "investment"  # Value-focused


class RelationshipHealth(str, Enum):
    """Client relationship health status."""

    THRIVING = "thriving"
    HEALTHY = "healthy"
    STABLE = "stable"
    AT_RISK = "at_risk"
    DECLINING = "declining"
    CHURNED = "churned"


class OutreachType(str, Enum):
    """Types of client outreach."""

    BIRTHDAY = "birthday"
    ANNIVERSARY = "anniversary"
    NEW_ARRIVAL = "new_arrival"
    PRIVATE_SALE = "private_sale"
    EVENT_INVITATION = "event_invitation"
    RESTOCK_ALERT = "restock_alert"
    WAITLIST_UPDATE = "waitlist_update"
    CHECK_IN = "check_in"
    THANK_YOU = "thank_you"
    WIN_BACK = "win_back"


class ClientScore(BaseModel):
    """Comprehensive client scoring."""

    client_id: str
    calculated_at: datetime

    # Overall scores (0-100)
    overall_score: float
    value_score: float
    engagement_score: float
    potential_score: float
    loyalty_score: float

    # Component scores
    recency_score: float  # How recently they purchased
    frequency_score: float  # How often they purchase
    monetary_score: float  # How much they spend

    # Predictions
    churn_risk: float  # Probability of churning (0-1)
    next_purchase_probability: float  # Likelihood of purchase in 30 days
    predicted_ltv: float  # Predicted lifetime value

    # Segment
    primary_segment: ClientSegment
    secondary_segments: list[ClientSegment]

    # Relationship
    relationship_health: RelationshipHealth
    days_since_last_contact: int
    days_since_last_purchase: int


class OutreachRecommendation(BaseModel):
    """Recommended outreach action for a client."""

    client_id: str
    outreach_type: OutreachType
    priority: int  # 1-10, higher is more urgent
    recommended_date: datetime
    channel: str  # email, phone, whatsapp, in_person
    message_template: str | None = None
    reason: str
    context: dict[str, Any] = {}


@dataclass
class ClientMetrics:
    """Key metrics about a client."""

    total_orders: int = 0
    total_spend: float = 0.0
    average_order_value: float = 0.0
    days_as_client: int = 0
    days_since_last_order: int = 0
    orders_last_12_months: int = 0
    spend_last_12_months: float = 0.0
    return_rate: float = 0.0
    brands_purchased: int = 0
    categories_purchased: int = 0
    waitlist_entries: int = 0
    events_attended: int = 0


class ClientIntelligence:
    """
    Service for client analytics and intelligence.

    Provides deep insights into client behavior,
    predictions, and relationship management.
    """

    def __init__(self) -> None:
        self._model = None
        logger.info("client_intelligence_initialized")

    async def calculate_client_score(
        self,
        client_id: str,
        metrics: ClientMetrics,
        profile_data: dict[str, Any] | None = None,
    ) -> ClientScore:
        """
        Calculate comprehensive score for a client.

        Args:
            client_id: Client identifier
            metrics: Client metrics data
            profile_data: Additional profile data

        Returns:
            Comprehensive client score
        """
        logger.debug("calculating_client_score", client_id=client_id)

        # Calculate RFM scores (Recency, Frequency, Monetary)
        recency_score = self._calculate_recency_score(metrics.days_since_last_order)
        frequency_score = self._calculate_frequency_score(
            metrics.orders_last_12_months,
            metrics.days_as_client,
        )
        monetary_score = self._calculate_monetary_score(metrics.average_order_value)

        # Calculate composite scores
        value_score = (monetary_score * 0.5 + frequency_score * 0.3 + recency_score * 0.2)
        engagement_score = self._calculate_engagement_score(metrics)
        potential_score = self._calculate_potential_score(metrics, profile_data)
        loyalty_score = self._calculate_loyalty_score(metrics)

        # Overall score
        overall_score = (
            value_score * 0.35 +
            engagement_score * 0.25 +
            potential_score * 0.20 +
            loyalty_score * 0.20
        )

        # Predictions
        churn_risk = self._predict_churn_risk(metrics, recency_score)
        next_purchase_prob = self._predict_next_purchase(metrics)
        predicted_ltv = self._predict_ltv(metrics)

        # Segmentation
        primary_segment = self._determine_primary_segment(
            metrics, overall_score, value_score
        )
        secondary_segments = self._determine_secondary_segments(metrics, profile_data)

        # Relationship health
        relationship_health = self._assess_relationship_health(
            metrics, recency_score, churn_risk
        )

        return ClientScore(
            client_id=client_id,
            calculated_at=datetime.now(timezone.utc),
            overall_score=overall_score,
            value_score=value_score,
            engagement_score=engagement_score,
            potential_score=potential_score,
            loyalty_score=loyalty_score,
            recency_score=recency_score,
            frequency_score=frequency_score,
            monetary_score=monetary_score,
            churn_risk=churn_risk,
            next_purchase_probability=next_purchase_prob,
            predicted_ltv=predicted_ltv,
            primary_segment=primary_segment,
            secondary_segments=secondary_segments,
            relationship_health=relationship_health,
            days_since_last_contact=metrics.days_since_last_order,  # Simplified
            days_since_last_purchase=metrics.days_since_last_order,
        )

    async def get_outreach_recommendations(
        self,
        client_id: str,
        client_score: ClientScore,
        profile_data: dict[str, Any],
        upcoming_events: list[dict[str, Any]] | None = None,
    ) -> list[OutreachRecommendation]:
        """
        Generate outreach recommendations for a client.

        Args:
            client_id: Client identifier
            client_score: Current client score
            profile_data: Client profile data
            upcoming_events: Brand events calendar

        Returns:
            List of outreach recommendations
        """
        recommendations = []
        now = datetime.now(timezone.utc)

        # Check for birthday outreach
        birthday = profile_data.get("birthday")
        if birthday:
            days_until_birthday = self._days_until_date(birthday)
            if 0 <= days_until_birthday <= 14:
                recommendations.append(
                    OutreachRecommendation(
                        client_id=client_id,
                        outreach_type=OutreachType.BIRTHDAY,
                        priority=9 if days_until_birthday <= 3 else 7,
                        recommended_date=now + timedelta(days=max(0, days_until_birthday - 3)),
                        channel="personal_shopper",
                        reason=f"Birthday in {days_until_birthday} days",
                        context={"birthday_date": str(birthday)},
                    )
                )

        # Check for win-back if churning
        if client_score.relationship_health in [
            RelationshipHealth.AT_RISK,
            RelationshipHealth.DECLINING,
        ]:
            recommendations.append(
                OutreachRecommendation(
                    client_id=client_id,
                    outreach_type=OutreachType.WIN_BACK,
                    priority=8,
                    recommended_date=now,
                    channel="phone",
                    reason=f"Relationship health: {client_score.relationship_health.value}",
                    context={
                        "churn_risk": client_score.churn_risk,
                        "days_inactive": client_score.days_since_last_purchase,
                    },
                )
            )

        # Check for check-in if high value but quiet
        if (
            client_score.value_score > 70 and
            client_score.days_since_last_contact > 30
        ):
            recommendations.append(
                OutreachRecommendation(
                    client_id=client_id,
                    outreach_type=OutreachType.CHECK_IN,
                    priority=6,
                    recommended_date=now + timedelta(days=3),
                    channel="whatsapp",
                    reason="High-value client, no recent contact",
                    context={"last_contact_days": client_score.days_since_last_contact},
                )
            )

        # Check for event invitations
        if client_score.primary_segment in [
            ClientSegment.ULTRA_VIP,
            ClientSegment.VIP,
        ] and upcoming_events:
            for event in upcoming_events[:2]:  # Limit to 2 events
                recommendations.append(
                    OutreachRecommendation(
                        client_id=client_id,
                        outreach_type=OutreachType.EVENT_INVITATION,
                        priority=7,
                        recommended_date=now,
                        channel="email",
                        reason=f"VIP client eligible for: {event.get('name')}",
                        context={"event": event},
                    )
                )

        # Sort by priority
        recommendations.sort(key=lambda r: r.priority, reverse=True)

        return recommendations

    async def segment_clients(
        self,
        client_scores: list[ClientScore],
    ) -> dict[ClientSegment, list[str]]:
        """
        Segment clients based on their scores.

        Returns:
            Dictionary mapping segments to client IDs
        """
        segments: dict[ClientSegment, list[str]] = {seg: [] for seg in ClientSegment}

        for score in client_scores:
            segments[score.primary_segment].append(score.client_id)

        return segments

    async def predict_best_contact_time(
        self,
        client_id: str,
        interaction_history: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Predict the best time to contact a client.

        Based on historical interaction patterns.
        """
        # Analyze interaction times
        # This would use ML in production
        return {
            "best_day": "Tuesday",
            "best_time": "10:00-12:00",
            "preferred_channel": "phone",
            "confidence": 0.85,
        }

    async def generate_client_summary(
        self,
        client_id: str,
        client_score: ClientScore,
        metrics: ClientMetrics,
        recent_interactions: list[dict[str, Any]],
    ) -> str:
        """
        Generate an AI-powered client summary for advisors.

        Returns a brief, actionable summary of the client.
        """
        summary_parts = []

        # Value summary
        if client_score.primary_segment == ClientSegment.ULTRA_VIP:
            summary_parts.append("Ultra-VIP client requiring white-glove service.")
        elif client_score.primary_segment == ClientSegment.VIP:
            summary_parts.append("VIP client with strong brand loyalty.")
        elif client_score.primary_segment == ClientSegment.DEVELOPING:
            summary_parts.append("Developing relationship with growth potential.")

        # Relationship health
        if client_score.relationship_health == RelationshipHealth.AT_RISK:
            summary_parts.append(
                f"⚠️ At risk - no purchase in {client_score.days_since_last_purchase} days."
            )
        elif client_score.relationship_health == RelationshipHealth.THRIVING:
            summary_parts.append("Relationship thriving with regular engagement.")

        # Key metrics
        summary_parts.append(
            f"Lifetime value: €{metrics.total_spend:,.0f} over {metrics.total_orders} orders."
        )

        return " ".join(summary_parts)

    # Private calculation methods

    def _calculate_recency_score(self, days_since_last: int) -> float:
        """Calculate recency score (0-100)."""
        if days_since_last <= 30:
            return 100
        elif days_since_last <= 60:
            return 85
        elif days_since_last <= 90:
            return 70
        elif days_since_last <= 180:
            return 50
        elif days_since_last <= 365:
            return 30
        else:
            return 10

    def _calculate_frequency_score(
        self,
        orders_12_months: int,
        days_as_client: int,
    ) -> float:
        """Calculate frequency score (0-100)."""
        if days_as_client < 30:
            return 50  # New client, neutral score

        # Luxury clients don't purchase often - adjust expectations
        if orders_12_months >= 6:
            return 100
        elif orders_12_months >= 4:
            return 85
        elif orders_12_months >= 2:
            return 70
        elif orders_12_months >= 1:
            return 50
        else:
            return 20

    def _calculate_monetary_score(self, aov: float) -> float:
        """Calculate monetary score based on AOV (0-100)."""
        if aov >= 10000:
            return 100
        elif aov >= 5000:
            return 90
        elif aov >= 2500:
            return 75
        elif aov >= 1000:
            return 60
        elif aov >= 500:
            return 40
        else:
            return 20

    def _calculate_engagement_score(self, metrics: ClientMetrics) -> float:
        """Calculate engagement score."""
        score = 50  # Base score

        if metrics.events_attended > 0:
            score += min(20, metrics.events_attended * 10)

        if metrics.waitlist_entries > 0:
            score += min(15, metrics.waitlist_entries * 5)

        if metrics.brands_purchased > 1:
            score += min(15, (metrics.brands_purchased - 1) * 5)

        return min(100, score)

    def _calculate_potential_score(
        self,
        metrics: ClientMetrics,
        profile_data: dict[str, Any] | None,
    ) -> float:
        """Calculate potential score for client growth."""
        score = 50

        # Growth trajectory
        if metrics.spend_last_12_months > metrics.total_spend * 0.5:
            score += 20  # Recent acceleration

        # Profile completeness indicates engagement
        if profile_data:
            if profile_data.get("lifestyle_interests"):
                score += 10
            if profile_data.get("preferred_brands"):
                score += 10

        return min(100, score)

    def _calculate_loyalty_score(self, metrics: ClientMetrics) -> float:
        """Calculate loyalty score."""
        score = 50

        # Tenure
        if metrics.days_as_client > 365 * 3:
            score += 20
        elif metrics.days_as_client > 365:
            score += 10

        # Low return rate
        if metrics.return_rate < 0.05:
            score += 15
        elif metrics.return_rate < 0.10:
            score += 10

        # Multi-brand purchases
        if metrics.brands_purchased > 2:
            score += 15

        return min(100, score)

    def _predict_churn_risk(
        self,
        metrics: ClientMetrics,
        recency_score: float,
    ) -> float:
        """Predict churn probability (0-1)."""
        # Simple heuristic - would use ML model in production
        base_risk = (100 - recency_score) / 100

        # Adjust for loyalty
        if metrics.days_as_client > 365 * 2:
            base_risk *= 0.7

        # Adjust for value
        if metrics.total_spend > 50000:
            base_risk *= 0.8

        return min(1.0, max(0.0, base_risk))

    def _predict_next_purchase(self, metrics: ClientMetrics) -> float:
        """Predict probability of purchase in next 30 days."""
        if metrics.orders_last_12_months == 0:
            return 0.1

        avg_days_between = 365 / max(1, metrics.orders_last_12_months)

        if metrics.days_since_last_order >= avg_days_between:
            return min(0.9, 0.5 + (metrics.days_since_last_order / avg_days_between) * 0.3)
        else:
            return max(0.1, 0.5 - ((avg_days_between - metrics.days_since_last_order) / avg_days_between) * 0.3)

    def _predict_ltv(self, metrics: ClientMetrics) -> float:
        """Predict lifetime value."""
        if metrics.days_as_client == 0:
            return 0

        # Annualize current spend and project 5 years
        annual_spend = (metrics.total_spend / max(1, metrics.days_as_client)) * 365
        return annual_spend * 5 * 0.8  # 80% retention assumption

    def _determine_primary_segment(
        self,
        metrics: ClientMetrics,
        overall_score: float,
        value_score: float,
    ) -> ClientSegment:
        """Determine primary client segment."""
        if value_score >= 95 and metrics.total_spend >= 100000:
            return ClientSegment.ULTRA_VIP
        elif value_score >= 85 or metrics.total_spend >= 50000:
            return ClientSegment.VIP
        elif value_score >= 70:
            return ClientSegment.HIGH_VALUE
        elif metrics.days_as_client < 90:
            return ClientSegment.NEW
        elif metrics.days_since_last_order > 180:
            return ClientSegment.DORMANT
        elif metrics.orders_last_12_months >= 2:
            return ClientSegment.DEVELOPING
        else:
            return ClientSegment.OCCASIONAL

    def _determine_secondary_segments(
        self,
        metrics: ClientMetrics,
        profile_data: dict[str, Any] | None,
    ) -> list[ClientSegment]:
        """Determine secondary segments for the client."""
        segments = []

        if metrics.categories_purchased >= 3:
            segments.append(ClientSegment.COLLECTOR)

        if profile_data and profile_data.get("gift_purchases", 0) > 2:
            segments.append(ClientSegment.GIFTER)

        return segments

    def _assess_relationship_health(
        self,
        metrics: ClientMetrics,
        recency_score: float,
        churn_risk: float,
    ) -> RelationshipHealth:
        """Assess overall relationship health."""
        if churn_risk >= 0.7:
            return RelationshipHealth.DECLINING
        elif churn_risk >= 0.5:
            return RelationshipHealth.AT_RISK
        elif recency_score >= 85:
            return RelationshipHealth.THRIVING
        elif recency_score >= 60:
            return RelationshipHealth.HEALTHY
        else:
            return RelationshipHealth.STABLE

    def _days_until_date(self, target_date: datetime | str) -> int:
        """Calculate days until a target date."""
        now = datetime.now(timezone.utc)

        if isinstance(target_date, str):
            target_date = datetime.fromisoformat(target_date)

        # Adjust year to current or next year for recurring dates
        target_this_year = target_date.replace(year=now.year)
        if target_this_year < now:
            target_this_year = target_this_year.replace(year=now.year + 1)

        return (target_this_year - now).days
