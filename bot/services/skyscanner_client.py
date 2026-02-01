"""Skyscanner Indicative Prices API client (optional)."""

from typing import Any, Dict, List

import httpx

from bot.models import SearchConfig
from config.settings import settings


def _normalize_iata(code: str) -> str:
    code = code.strip().upper()
    if len(code) == 3 and code.isalpha():
        return code
    city_to_iata = {
        "CDMX": "MEX", "MEXICO": "MEX", "MEXICO CITY": "MEX",
        "JAPON": "NRT", "JAPAN": "NRT", "TOKYO": "NRT", "TOKIO": "NRT",
        "USA": "JFK", "NEW YORK": "JFK",
    }
    return city_to_iata.get(code, code[:3] if len(code) >= 3 else code)


def search_flights(config: SearchConfig) -> List[Dict[str, Any]]:
    """Search flights via Skyscanner Indicative API. Returns normalized offer list."""
    if not settings.SKYSCANNER_API_KEY:
        return []

    origin = _normalize_iata(config.origin)
    dest = _normalize_iata(config.destination)
    dep = config.departure_date
    ret = config.return_date

    if not dep:
        return []

    query_legs = [
        {
            "originPlace": {"queryPlace": {"iata": origin}},
            "destinationPlace": {"queryPlace": {"iata": dest}},
            "date": {
                "year": dep.year,
                "month": dep.month,
                "day": dep.day,
            },
        }
    ]
    if ret and config.trip_type.value != "oneway":
        query_legs.append({
            "originPlace": {"queryPlace": {"iata": dest}},
            "destinationPlace": {"queryPlace": {"iata": origin}},
            "date": {"year": ret.year, "month": ret.month, "day": ret.day},
        })

    body = {
        "query": {
            "market": "MX",
            "locale": "es-MX",
            "currency": "MXN",
            "queryLegs": query_legs,
        }
    }

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                "https://partners.api.skyscanner.net/apiservices/v3/flights/indicative/search",
                json=body,
                headers={"x-api-key": settings.SKYSCANNER_API_KEY},
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            return _parse_response(data, config)
    except Exception:
        return []


def _parse_response(data: Dict[str, Any], config: SearchConfig) -> List[Dict[str, Any]]:
    """Parse Skyscanner response into normalized offers."""
    results = []
    quotes = data.get("content", {}).get("results", {}).get("quotes", {})
    if not isinstance(quotes, dict):
        return []

    dep_str = config.departure_date.strftime("%Y-%m-%d") if config.departure_date else ""
    ret_str = config.return_date.strftime("%Y-%m-%d") if config.return_date else None

    for qid, q in quotes.items():
        if not isinstance(q, dict):
            continue
        price_obj = q.get("minPrice", {}) or q.get("price", {})
        if isinstance(price_obj, (int, float)):
            price = float(price_obj)
        else:
            price = float(price_obj.get("amount", 0) or price_obj.get("value", 0))

        leg = q.get("legIds", [])
        if isinstance(leg, list) and leg:
            leg = leg[0]
        carriers = q.get("carrierIds", [])
        if not isinstance(carriers, list):
            carriers = [carriers] if carriers else []

        results.append({
            "id": qid,
            "price": price,
            "currency": "MXN",
            "departure_date": dep_str,
            "return_date": ret_str,
            "segments": [],
            "carriers": carriers,
            "source": "skyscanner",
        })

    return results[:30]
