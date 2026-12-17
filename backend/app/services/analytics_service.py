import logging
from typing import List, Dict, Any

from app.db.session import get_db_session
from app.db.repository import (
    count_analyses_db,
    count_predictions_by_category_db,
    get_attack_distribution_db,
    get_analysis_history_db,
)
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    AttackDistributionResponse,
    HistoryResponse,
)
from app.core.config import settings

logger = logging.getLogger(__name__)

async def get_analytics_overview_data() -> AnalyticsOverviewResponse:
    """
    Fetches data for the analytics overview.
    """
    async with get_db_session() as db:
        total_analyses = await count_analyses_db(db)
        prediction_counts = await count_predictions_by_category_db(db)
        
        # Fetch attack distribution details (including total known attacks)
        attack_distributions, total_known_attacks = await get_attack_distribution_db(db)
        
        # Determine model usage counts (simplified: count analyses per model)
        # A more sophisticated approach might track unique models used per analysis.
        # For now, let's assume we can query this directly or derive it.
        # This requires a query that groups analyses by model_id and counts them.
        # Placeholder: Fetching model usage counts requires a dedicated DB query.
        # Example:
        # model_usage_counts = await get_model_usage_counts_db(db) # Hypothetical function
        model_usage_counts = {} # Placeholder

        return AnalyticsOverviewResponse(
            total_analyses=total_analyses,
            normal_count=prediction_counts.get("normal_count", 0),
            known_attack_count=prediction_counts.get("known_attack_count", 0),
            potential_unknown_count=prediction_counts.get("potential_unknown_count", 0),
            model_usage_counts=model_usage_counts,
        )

async def get_attack_distribution_data() -> AttackDistributionResponse:
    """
    Fetches data for the attack distribution.
    """
    async with get_db_session() as db:
        distributions, total_known_attacks = await get_attack_distribution_db(db)
        
        return AttackDistributionResponse(
            total_known_attacks=total_known_attacks,
            distributions=distributions,
        )

async def get_analysis_history_data(limit: int = 10) -> HistoryResponse:
    """
    Fetches recent analysis history.
    """
    async with get_db_session() as db:
        history_items = await get_analysis_history_db(db, limit=limit)
        total_history_items = len(history_items) # Note: This is limited by the query's limit. A separate count might be needed for true total.
        
        return HistoryResponse(
            analyses=history_items,
            total=total_history_items, # This reflects the number of items returned, not necessarily the total in DB
        )
