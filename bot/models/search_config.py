"""Pydantic models for search configuration."""

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TripType(str, Enum):
    """Type of flight search."""

    ROUNDTRIP = "roundtrip"
    ONEWAY = "oneway"
    MULTIDESTINO = "multidestino"


class SearchConfig(BaseModel):
    """Structured search configuration extracted from natural language."""

    origin: str = Field(..., description="Origin city or IATA code (e.g. MEX, CDMX)")
    destination: str = Field(..., description="Destination city or IATA code (e.g. JPN, NRT)")
    departure_date: Optional[date] = Field(None, description="Outbound date")
    return_date: Optional[date] = Field(None, description="Return date for roundtrip")
    passengers: int = Field(default=1, ge=1, le=9, description="Number of passengers")
    trip_type: TripType = Field(default=TripType.ROUNDTRIP, description="Trip type")
    needs_clarification: bool = Field(default=False, description="If True, AI could not extract all required fields")
    clarification_question: Optional[str] = Field(None, description="Question to ask user when needs_clarification")

    def to_summary(self) -> str:
        """Short summary for display (e.g. MEX->JPN 8-14 feb)."""
        dep = self.departure_date.strftime("%d %b") if self.departure_date else "?"
        ret = self.return_date.strftime("%d %b") if self.return_date else "-"
        return f"{self.origin}→{self.destination} {dep} - {ret}"

    def model_dump_json_compat(self) -> dict:
        """Serialize for JSON storage (convert dates to ISO strings)."""
        d = self.model_dump()
        if d.get("departure_date"):
            d["departure_date"] = d["departure_date"].isoformat()
        if d.get("return_date"):
            d["return_date"] = d["return_date"].isoformat()
        if "trip_type" in d and hasattr(d["trip_type"], "value"):
            d["trip_type"] = d["trip_type"].value
        return d

    @classmethod
    def from_storage(cls, data: dict) -> "SearchConfig":
        """Deserialize from stored JSON."""
        if isinstance(data.get("departure_date"), str):
            data["departure_date"] = date.fromisoformat(data["departure_date"]) if data["departure_date"] else None
        if isinstance(data.get("return_date"), str):
            data["return_date"] = date.fromisoformat(data["return_date"]) if data["return_date"] else None
        if isinstance(data.get("trip_type"), str):
            data["trip_type"] = TripType(data["trip_type"])
        return cls(**data)
