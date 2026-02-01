"""Orchestrate flight search across APIs, analyze and classify offers."""

import asyncio
from typing import Any, Dict, List

from bot.ai.offer_analyzer import analyze_offer
from bot.models import SearchConfig
from bot.services.amadeus_client import search_flights as amadeus_search
from bot.services.price_analyzer import get_deal_offers
from bot.services.skyscanner_client import search_flights as skyscanner_search


async def run_search(config: SearchConfig) -> Dict[str, Any]:
    """
    Run flight search, classify deals, analyze with AI.
    Returns: {
        "config": SearchConfig,
        "all_offers": [...],
        "deal_offers": [...],  # red + orange, each with ai_analysis
        "mean_price": float,
        "total_found": int,
    }
    """
    loop = asyncio.get_event_loop()
    amadeus_results = await loop.run_in_executor(None, lambda: amadeus_search(config))
    skyscanner_results = await loop.run_in_executor(None, lambda: skyscanner_search(config))

    all_offers = amadeus_results + skyscanner_results
    deal_offers = get_deal_offers(all_offers)

    mean = sum(float(o.get("price", 0) or 0) for o in all_offers) / len(all_offers) if all_offers else 0
    route = config.to_summary()

    for offer in deal_offers:
        ai_result = await analyze_offer(offer, route)
        offer["ai_analysis"] = ai_result

    return {
        "config": config,
        "all_offers": all_offers,
        "deal_offers": deal_offers,
        "mean_price": mean,
        "total_found": len(all_offers),
    }
