"""Format messages and build deep links for Telegram."""

from typing import Any, Dict, List, Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from bot.models import SearchConfig
from bot.services.image_resolver import get_destination_image_url, get_first_airline_logo


def skyscanner_deep_link(origin: str, dest: str, dep: str, ret: Optional[str]) -> str:
    """Build Skyscanner search URL."""
    base = f"https://www.skyscanner.com/transport/flights/{origin.lower()}/{dest.lower()}/{dep}/"
    return base + (ret or dep)


def kiwi_deep_link(origin: str, dest: str, dep: str, ret: Optional[str]) -> str:
    """Build Kiwi search URL."""
    base = f"https://www.kiwi.com/en/search/results/{origin.lower()}-{dest.lower()}/{dep}/"
    return base + (ret or dep)


def format_status_message(
    config: SearchConfig,
    deal_count: int,
    total_found: int,
    from_cron: bool,
) -> str:
    """Format the simple status report message."""
    summary = config.to_summary()
    cron_note = " (cron)" if from_cron else ""
    return f"Búsqueda completada{cron_note}: {summary}. {deal_count} ofertas destacadas de {total_found} encontradas."


def format_offer_message(offer: Dict[str, Any], config: SearchConfig) -> str:
    """Format a single offer for Telegram."""
    price = offer.get("price", 0)
    curr = offer.get("currency", "USD")
    pct = offer.get("percent_below_mean", 0)
    tier = offer.get("tier", "normal")
    carriers = offer.get("carriers", [])

    tier_emoji = "🔴" if tier == "red" else "🟠"
    label = "Super oferta" if tier == "red" else "Buena oferta"
    carrier_str = ", ".join(str(c) for c in carriers[:3]) if carriers else "—"

    ai = offer.get("ai_analysis", {})
    reasoning = ai.get("reasoning", "")

    segs = offer.get("segments", [])
    stops = len(segs) - 1 if len(segs) > 1 else 0
    escalas = f"{stops} escala(s)" if stops else "Directo"

    parts = [
        f"{tier_emoji} {label}",
        f"💰 ${price:,.0f} {curr} ({pct:.1f}% debajo de la media)",
        f"✈️ {carrier_str} · {escalas}",
        f"💭 {reasoning}",
    ]
    return "\n".join(parts)


def build_delete_keyboard(search_id: str) -> InlineKeyboardMarkup:
    """Inline keyboard with Eliminar button."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Eliminar", callback_data=f"remove:{search_id}")],
    ])


def build_offer_keyboard(offer: Dict[str, Any], config: SearchConfig) -> InlineKeyboardMarkup:
    """Inline keyboard with Skyscanner and Kiwi links."""
    dep = config.departure_date.strftime("%Y-%m-%d") if config.departure_date else ""
    ret = config.return_date.strftime("%Y-%m-%d") if config.return_date else None
    origin = (config.origin or "MEX")[:3]
    dest = (config.destination or "NRT")[:3]

    sk_url = skyscanner_deep_link(origin, dest, dep, ret)
    kiwi_url = kiwi_deep_link(origin, dest, dep, ret)

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Ver en Skyscanner", url=sk_url),
            InlineKeyboardButton("Ver en Kiwi", url=kiwi_url),
        ],
    ])


def get_offer_image_url(offer: Dict[str, Any], config: SearchConfig) -> Optional[str]:
    """Get image URL for offer (airline logo or destination)."""
    carriers = offer.get("carriers", [])
    logo = get_first_airline_logo(carriers)
    if logo:
        return logo
    return get_destination_image_url(config.destination)
