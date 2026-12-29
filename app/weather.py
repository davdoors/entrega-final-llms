"""Previsión diaria de Open-Meteo para lugares de la guía de Tenerife."""
from datetime import date as Date, timedelta

import httpx
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from app.dates import TIMEZONE, canary_date
from app.locations import LocationError, resolve_location
from app.tools import Tool


class WeatherArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    location: str = Field(min_length=1, max_length=80)
    date: Date = Field(strict=True, description="Fecha local de Canarias en formato AAAA-MM-DD.")


def get_weather(arguments: str) -> dict:
    try:
        args = WeatherArgs.model_validate_json(arguments)
        day = args.date
        iso_day = day.isoformat()
    except ValidationError:
        return {"error": "Indica un lugar y una fecha válida en formato AAAA-MM-DD."}

    try:
        place, entry = resolve_location(args.location)
    except LocationError as exc:
        return {"error": str(exc), "date": iso_day}

    context = {"location": place, "date": iso_day}
    if "reference" in entry:
        context["reference"] = entry["reference"]
    start = canary_date()
    end = start + timedelta(days=15)
    if not start <= day <= end:
        return {**context, "error": f"Elige una fecha entre {start} y {end}, ambos incluidos."}

    coordinates = {k: entry[k] for k in ("latitude", "longitude", "elevation") if k in entry}
    try:
        response = httpx.get("https://api.open-meteo.com/v1/forecast", params={
            **coordinates, "timezone": TIMEZONE,
            "start_date": iso_day, "end_date": iso_day,
            "daily": "temperature_2m_min,temperature_2m_max,precipitation_probability_max",
        }, timeout=5)
        response.raise_for_status()
        daily = response.json()["daily"]
        if daily["time"] != [iso_day]:
            raise ValueError
        number = TypeAdapter(float, config=ConfigDict(strict=True, allow_inf_nan=False))
        low = number.validate_python(daily["temperature_2m_min"][0])
        high = number.validate_python(daily["temperature_2m_max"][0])
        rain = number.validate_python(daily["precipitation_probability_max"][0])
        if low > high or not 0 <= rain <= 100:
            raise ValueError
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        return {**context, "error": "Previsión no disponible. Inténtalo más tarde."}
    return {**context, "source": "Open-Meteo", "min_c": low, "max_c": high,
            "max_precipitation_probability_pct": rain}


def weather_tool() -> Tool:
    return Tool("get_weather", f"Previsión diaria. Hoy en Canarias es {canary_date()}. "
                "Usa el lugar exacto y la fecha solicitada, incluso fuera de cobertura.",
                WeatherArgs.model_json_schema(), get_weather)
