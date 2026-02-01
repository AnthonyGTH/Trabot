"""Amadeus API client for flight search."""

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from bot.models import SearchConfig
from config.settings import settings


def _get_client():
    """Lazy import and init Amadeus client."""
    from amadeus import Client, ResponseError
    return Client(
        client_id=settings.AMADEUS_CLIENT_ID,
        client_secret=settings.AMADEUS_CLIENT_SECRET,
    )


def _expand_dates(d: date, delta_days: int = 2) -> List[date]:
    """Expand date to range +/- delta_days."""
    return [d + timedelta(days=i) for i in range(-delta_days, delta_days + 1)]


def _normalize_iata(code: str) -> str:
    """Ensure we have 3-letter IATA. Some inputs may be city names."""
    code = code.strip().upper()
    if len(code) == 3 and code.isalpha():
        return code
    city_to_iata = {
        "CDMX": "MEX", "MEXICO": "MEX", "MEXICO CITY": "MEX",
        "JAPON": "NRT", "JAPAN": "NRT", "TOKYO": "NRT", "TOKIO": "NRT",
        "USA": "JFK", "NEW YORK": "JFK", "NUEVA YORK": "JFK",
    }
    return city_to_iata.get(code, code[:3] if len(code) >= 3 else code)


def search_flights(config: SearchConfig) -> List[Dict[str, Any]]:
    """
    Search flights via Amadeus. Returns list of flight offer dicts.
    Expands dates ±2 days when available.
    """
    if not settings.AMADEUS_CLIENT_ID or not settings.AMADEUS_CLIENT_SECRET:
        return []

    origin = _normalize_iata(config.origin)
    dest = _normalize_iata(config.destination)
    adults = str(config.passengers)
    results: List[Dict[str, Any]] = []

    dep_dates = [config.departure_date] if config.departure_date else [date.today()]
    if config.departure_date:
        dep_dates = _expand_dates(config.departure_date)[:5]

    return_dates: List[Optional[date]] = []
    if config.return_date:
        return_dates = _expand_dates(config.return_date)[:5]
    else:
        return_dates = [None]

    try:
        amadeus = _get_client()
        seen = set()

        for dep in dep_dates:
            dep_str = dep.strftime("%Y-%m-%d")
            for ret in return_dates:
                if config.trip_type.value == "oneway":
                    ret_str = None
                else:
                    ret_str = ret.strftime("%Y-%m-%d") if ret else dep_str

                try:
                    params = {
                        "originLocationCode": origin,
                        "destinationLocationCode": dest,
                        "departureDate": dep_str,
                        "adults": adults,
                    }
                    if ret_str and config.trip_type.value != "oneway":
                        params["returnDate"] = ret_str

                    resp = amadeus.shopping.flight_offers_search.get(**params)
                    if resp and hasattr(resp, "data") and resp.data:
                        for offer in resp.data:
                            key = str(offer.get("id", ""))
                            if key and key not in seen:
                                seen.add(key)
                                results.append(_normalize_offer(offer, dep_str, ret_str))
                    if len(results) >= 30:
                        return results[:30]
                except Exception:
                    continue

    except Exception:
        pass

    return results


def _normalize_offer(offer: Dict[str, Any], dep_date: str, return_date: Optional[str]) -> Dict[str, Any]:
    """Normalize Amadeus offer to common format."""
    price = 0.0
    currency = "USD"
    tp = offer.get("travelerPricings", [{}])
    price_obj = (tp[0].get("price") if tp else {}) or offer.get("price", {})
    if price_obj:
        total = price_obj.get("total") or price_obj.get("grandTotal") or "0"
        price = float(total) if isinstance(total, (int, float)) else float(str(total).replace(",", ""))
        currency = price_obj.get("currency", "USD")

    segments = []
    for it in offer.get("itineraries", []):
        for seg in it.get("segments", []):
            dep = seg.get("departure", {}).get("iataCode", "")
            arr = seg.get("arrival", {}).get("iataCode", "")
            carrier = seg.get("carrierCode", "")
            segments.append({"departure": dep, "arrival": arr, "carrier": carrier})

    return {
        "id": offer.get("id"),
        "price": price,
        "currency": currency,
        "departure_date": dep_date,
        "return_date": return_date,
        "segments": segments,
        "carriers": list({s.get("carrier") for s in segments if s.get("carrier")}),
        "source": "amadeus",
    }
