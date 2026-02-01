"""Classify flight offers by percentage below mean (red/orange)."""

from typing import Any, Dict, List, Literal

OfferTier = Literal["red", "orange", "normal"]


def compute_mean_price(offers: List[Dict[str, Any]]) -> float:
    """Compute mean price from offers."""
    if not offers:
        return 0.0
    prices = [float(o.get("price", 0) or 0) for o in offers]
    prices = [p for p in prices if p > 0]
    return sum(prices) / len(prices) if prices else 0.0


def classify_offer(price: float, mean_price: float) -> tuple[OfferTier, float]:
    """
    Classify offer: red (>=25% below mean), orange (5-25% below), normal.
    Returns (tier, percent_below_mean). percent_below_mean is 0 if at/above mean.
    """
    if mean_price <= 0:
        return "normal", 0.0
    pct_below = ((mean_price - price) / mean_price) * 100
    if pct_below >= 25:
        return "red", pct_below
    if pct_below >= 5:
        return "orange", pct_below
    return "normal", max(0.0, pct_below)


def analyze_offers(offers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Add tier and percent_below_mean to each offer.
    Filter to red and orange only for "deal" reporting (plan says show those).
    """
    mean = compute_mean_price(offers)
    enriched = []
    for o in offers:
        price = float(o.get("price", 0) or 0)
        tier, pct = classify_offer(price, mean)
        o2 = {**o, "mean_price": mean, "tier": tier, "percent_below_mean": pct}
        enriched.append(o2)
    return enriched


def get_deal_offers(offers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return only red and orange offers, sorted by percent_below_mean descending."""
    analyzed = analyze_offers(offers)
    deals = [o for o in analyzed if o.get("tier") in ("red", "orange")]
    return sorted(deals, key=lambda x: x.get("percent_below_mean", 0), reverse=True)
