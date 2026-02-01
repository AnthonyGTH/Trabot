"""Resolve airline logos and destination images."""

from typing import Optional

# IATA code -> domain for Clearbit logo (logo.clearbit.com/domain)
AIRLINE_DOMAINS = {
    "AA": "aa.com",
    "AM": "aeromexico.com",
    "DL": "delta.com",
    "UA": "united.com",
    "BA": "britishairways.com",
    "AF": "airfrance.com",
    "KL": "klm.com",
    "JL": "jal.co.jp",
    "NH": "ana.co.jp",
    "SQ": "singaporeair.com",
    "EK": "emirates.com",
    "LX": "swiss.com",
    "LH": "lufthansa.com",
    "IB": "iberia.com",
    "TK": "turkishairlines.com",
    "AC": "aircanada.com",
    "B6": "jetblue.com",
    "WN": "southwest.com",
    "AS": "alaskaair.com",
}


def get_airline_logo_url(carrier_code: str) -> Optional[str]:
    """Return Clearbit logo URL for airline, or None."""
    code = (carrier_code or "").strip().upper()[:2]
    domain = AIRLINE_DOMAINS.get(code)
    if domain:
        return f"https://logo.clearbit.com/{domain}"
    return None


def get_destination_image_url(destination_code: str) -> Optional[str]:
    """Return Unsplash source URL for destination. Uses city/country mapping."""
    dest = (destination_code or "").strip().upper()
    # Unsplash Source: https://source.unsplash.com/400x300/?keyword
    city_keywords = {
        "NRT": "tokyo",
        "HND": "tokyo",
        "MEX": "mexico city",
        "JFK": "new york",
        "LAX": "los angeles",
        "CDG": "paris",
        "LHR": "london",
        "FCO": "rome",
        "MAD": "madrid",
    }
    keyword = city_keywords.get(dest, dest.lower())
    return f"https://source.unsplash.com/400x300/?{keyword}"


def get_first_airline_logo(carriers: list) -> Optional[str]:
    """Get logo URL from first carrier in list."""
    if not carriers:
        return None
    first = carriers[0] if isinstance(carriers[0], str) else str(carriers[0])
    return get_airline_logo_url(first)
