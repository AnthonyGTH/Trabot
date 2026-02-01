"""Extract SearchConfig from natural language using OpenAI."""

import json
import re
from datetime import date
from typing import Optional

from bot.models import SearchConfig, TripType
from config.settings import settings


SYSTEM_PROMPT = """Eres un asistente que extrae datos de vuelos desde texto en español.
Responde SOLO con un objeto JSON válido, sin markdown ni texto adicional.
Usa el año actual para fechas cuando no se especifique."""

USER_PROMPT_TEMPLATE = """Extrae los datos de búsqueda de vuelo del siguiente texto:

"{text}"

Devuelve un JSON con:
- origin: código IATA o nombre de ciudad/aeropuerto (ej: MEX, CDMX, Mexico City, AICM)
- destination: código IATA o nombre (ej: NRT, HND, JPN, Tokyo, Japon)
- departure_date: fecha ida en formato YYYY-MM-DD (año actual si no se indica)
- return_date: fecha vuelta en YYYY-MM-DD, o null si es oneway
- passengers: número de pasajeros (default 1)
- trip_type: "roundtrip" | "oneway" | "multidestino"
- needs_clarification: true solo si falta información crítica (origen o destino)
- clarification_question: pregunta corta si needs_clarification es true, sino null"""


async def parse_search_query(text: str) -> SearchConfig:
    """Parse natural language into SearchConfig using OpenAI."""
    if not settings.OPENAI_API_KEY:
        return _fallback_parse(text)

    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": USER_PROMPT_TEMPLATE.format(text=text)},
            ],
            temperature=0.2,
            max_tokens=400,
        )
        raw = response.choices[0].message.content.strip()
        return _parse_ai_response(raw, text)
    except Exception:
        return _fallback_parse(text)


def _parse_ai_response(raw: str, original_text: str) -> SearchConfig:
    """Parse AI JSON response into SearchConfig."""
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```\s*$", "", raw)
    raw = raw.strip()

    data = json.loads(raw)

    dep = data.get("departure_date")
    ret = data.get("return_date")
    if isinstance(dep, str):
        dep = date.fromisoformat(dep) if dep else None
    if isinstance(ret, str):
        ret = date.fromisoformat(ret) if ret else None

    trip = data.get("trip_type", "roundtrip")
    if isinstance(trip, str):
        trip = TripType(trip) if trip in [t.value for t in TripType] else TripType.ROUNDTRIP

    return SearchConfig(
        origin=data.get("origin", "MEX"),
        destination=data.get("destination", ""),
        departure_date=dep,
        return_date=ret,
        passengers=int(data.get("passengers", 1)),
        trip_type=trip,
        needs_clarification=bool(data.get("needs_clarification", False)),
        clarification_question=data.get("clarification_question"),
    )


def _fallback_parse(text: str) -> SearchConfig:
    """Simple regex fallback when OpenAI is unavailable."""
    text_lower = text.lower()
    origin = "MEX"
    destination = ""
    dep = None
    ret = None

    origin_aliases = {
        "cdmx": "MEX",
        "mexico city": "MEX",
        "aicm": "MEX",
        "benito juarez": "MEX",
        "mex": "MEX",
    }
    for alias, code in origin_aliases.items():
        if alias in text_lower and "desde" in text_lower:
            origin = code
            break

    dest_aliases = {
        "japon": "NRT",
        "tokyo": "NRT",
        "tokio": "NRT",
        "narita": "NRT",
        "usa": "JFK",
        "estados unidos": "JFK",
        "nueva york": "JFK",
    }
    for alias, code in dest_aliases.items():
        if alias in text_lower:
            destination = code
            break

    if not destination:
        destination = "NRT"

    month_map = {
        "ene": 1, "jan": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
        "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12,
    }
    year = date.today().year
    day_match = re.findall(
        r"(\d{1,2})\s+(?:de\s+)?(ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)",
        text_lower,
    )
    if day_match:
        dep = date(year, month_map.get(day_match[0][1], 2), int(day_match[0][0]))
    if len(day_match) >= 2:
        ret = date(year, month_map.get(day_match[1][1], 2), int(day_match[1][0]))

    trip = TripType.ROUNDTRIP if ret else TripType.ONEWAY

    return SearchConfig(
        origin=origin,
        destination=destination,
        departure_date=dep,
        return_date=ret,
        passengers=1,
        trip_type=trip,
        needs_clarification=not (origin and destination),
        clarification_question="¿Cuál es el origen y destino?" if not (origin and destination) else None,
    )
