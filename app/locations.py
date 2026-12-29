"""Catálogo de lugares de Tenerife y resolución de nombres de la guía."""
import json
from functools import lru_cache
from pathlib import Path
from unicodedata import normalize

CATALOG = Path(__file__).resolve().parents[1] / "data" / "locations.json"


def key(name: str) -> str:
    text = normalize("NFD", name.casefold()).replace("\u0301", "")
    return " ".join(text.replace("-", " ").replace("’", "'").split())


@lru_cache(maxsize=1)
def load_catalog(path: Path) -> tuple[dict, dict, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    locations = data["locations"]
    names = {}
    for place, entry in locations.items():
        if not (28 <= entry["latitude"] <= 28.61 and -16.94 <= entry["longitude"] <= -16.09):
            raise ValueError(f"Coordenadas fuera de rango para {place}")
        for label in [place, *entry["aliases"]]:
            matches = names.setdefault(key(label), [])
            if place not in matches:
                matches.append(place)
    areas = {key(name): options for name, options in data["areas"].items()}
    return locations, names, areas


class LocationError(ValueError):
    """El catálogo no permite identificar un único punto."""


def resolve_location(name: str) -> tuple[str, dict]:
    try:
        locations, names, areas = load_catalog(CATALOG)
    except (OSError, ValueError, KeyError, TypeError):
        raise LocationError("Catálogo de lugares no disponible. Inténtalo más tarde.") from None

    label = key(name)
    matches = names.get(label, [])
    if len(matches) != 1:
        options = matches or areas.get(label, [])
        error = "Indica un lugar concreto de la guía de Tenerife."
        if options:
            error += " Por ejemplo, " + " o ".join(options) + "."
        raise LocationError(error)

    place = matches[0]
    return place, locations[place]
