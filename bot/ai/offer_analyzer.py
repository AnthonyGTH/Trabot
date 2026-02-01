"""AI analysis of whether a flight offer is worth it."""

import json
import re
from typing import Any, Dict, Optional

from config.settings import settings


async def analyze_offer(offer: Dict[str, Any], route_summary: str) -> Dict[str, Any]:
    """
    Use OpenAI to evaluate if the offer is worth it.
    Returns dict with: confidence_score, vale_la_pena, reasoning, telegram_message
    """
    if not settings.OPENAI_API_KEY:
        return _default_analysis(offer)

    price = offer.get("price", 0)
    pct = offer.get("percent_below_mean", 0)
    tier = offer.get("tier", "normal")
    carriers = offer.get("carriers", [])
    segments = offer.get("segments", [])

    prompt = f"""Analiza esta oferta de vuelo y determina si vale la pena.

Ruta: {route_summary}
Precio: {price}
Porcentaje debajo de la media: {pct:.1f}%
Clasificación: {tier} (rojo=super oferta, naranja=buena oferta)
Aerolíneas: {carriers}
Escalas: {len(segments) - 1 if segments else 0}

Responde SOLO con un JSON válido:
- confidence_score: número 0-1
- vale_la_pena: true/false
- reasoning: explicación corta en español (máx 80 caracteres)
- telegram_message: mensaje para mostrar (máx 150 caracteres)"""

    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        resp = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Eres un analista de ofertas de vuelos. Responde SOLO en JSON válido."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=200,
        )
        raw = resp.choices[0].message.content.strip()
        return _parse_response(raw, offer)
    except Exception:
        return _default_analysis(offer)


def _parse_response(raw: str, offer: Dict[str, Any]) -> Dict[str, Any]:
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```\s*$", "", raw).strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return _default_analysis(offer)

    return {
        "confidence_score": float(data.get("confidence_score", 0.5)),
        "vale_la_pena": bool(data.get("vale_la_pena", True)),
        "reasoning": str(data.get("reasoning", "Análisis automático")),
        "telegram_message": str(data.get("telegram_message", "Revisa esta oferta.")),
    }


def _default_analysis(offer: Dict[str, Any]) -> Dict[str, Any]:
    tier = offer.get("tier", "normal")
    pct = offer.get("percent_below_mean", 0)
    vale = tier in ("red", "orange") and pct >= 5
    return {
        "confidence_score": 0.6 if vale else 0.4,
        "vale_la_pena": vale,
        "reasoning": "Oferta por debajo de la media" if vale else "Precio cerca de la media",
        "telegram_message": "Revisa esta oferta." if vale else "Precio promedio.",
    }
