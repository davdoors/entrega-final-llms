import json
from datetime import date
from unittest.mock import MagicMock

import httpx
import pytest
from openai.types.chat import ChatCompletionMessage

from app import locations as catalog, weather
from app.config import Settings
from app.tools import request_tools


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(weather, "canary_date", lambda: date(2026, 12, 29))
    get = MagicMock()
    monkeypatch.setattr(httpx, "get", get)
    return get


@pytest.mark.parametrize("arguments", [
    "{", "{}", '{"location":"Adeje","date":"2026-02-30"}',
    '{"location":"Adeje","date":"2026-12-28"}',
    '{"location":"Adeje","date":"2027-01-14"}',
    '{"location":"Tenerife","date":"2026-12-29"}',
    '{"location":"Adeje","date":"2026-12-29","url":"other"}',
])
def test_bad_arguments(offline, arguments):
    assert "error" in weather.get_weather(arguments)
    offline.assert_not_called()


@pytest.mark.parametrize("day", ["2026-12-29", "2027-01-13"])
def test_forecast(offline, day):
    daily = {"time": [day], "temperature_2m_min": [12], "temperature_2m_max": [19],
             "precipitation_probability_max": [0]}
    offline.return_value.json.return_value = {"daily": daily}
    args = json.dumps({"location": "la laguna", "date": day})
    result = weather.get_weather(args)
    assert result["location"] == "San Cristóbal de La Laguna"
    assert result["max_c"] == 19 and result["max_precipitation_probability_pct"] == 0
    params = offline.call_args.kwargs["params"]
    assert params["latitude"] == 28.4853 and params["timezone"] == "Atlantic/Canary"
    daily["temperature_2m_max"] = [None]
    assert "error" in weather.get_weather(args)
    daily["time"] = ["1999-12-31"]
    assert "error" in weather.get_weather(args)
    offline.side_effect = httpx.ReadTimeout("private")
    assert "private" not in weather.get_weather(args)["error"]


@pytest.mark.parametrize("count", [0, 1, 3, 4])
def test_tool_protocol(offline, count):
    client = MagicMock()
    calls = [{"id": str(i), "type": "function", "function": {
        "name": "get_weather", "arguments": '{"location":"Adeje","date":"2026-12-29"}'
    }} for i in range(count)]
    create = client.chat.completions.create
    create.return_value.choices[0].message = ChatCompletionMessage(role="assistant", tool_calls=calls)
    messages = [{"role": "system", "content": "Reglas"}, {"role": "user", "content": "Pregunta"}]
    offline.side_effect = httpx.ConnectError("offline")
    results = request_tools(client, Settings(_env_file=None), messages, weather.weather_tool())
    assert create.call_args.kwargs["tool_choice"] == "auto"
    assert offline.call_count == (count if count <= 3 else 0)
    if count > 3:
        assert "máximo" in results[0]["error"]
    else:
        assert [m["tool_call_id"] for m in messages[3:]] == [c["id"] for c in calls]
        assert all("error" in r for r in results)


def test_catalog_coordinates_and_aliases(offline):
    locations, names, areas = catalog.load_catalog(catalog.CATALOG)
    assert len(locations) >= 119
    assert all(name in locations for choices in areas.values() for name in choices)
    assert not names.keys() & areas.keys()
    offline.return_value.json.return_value = {"daily": {
        "time": ["2026-12-29"], "temperature_2m_min": [10], "temperature_2m_max": [19],
        "precipitation_probability_max": [0],
    }}
    for place, entry in locations.items():
        assert entry["source"].startswith(("https://www.openstreetmap.org/", "https://www.geonames.org/"))
        assert place == "Adeje" or 1 <= entry["page"] <= 25
        for label in [place, *entry["aliases"]]:
            if len(names[catalog.key(label)]) > 1:
                assert label.startswith("Iglesia de ")
                continue
            result = weather.get_weather(json.dumps({"location": label, "date": "2026-12-29"}))
            assert result["location"] == place
            assert result.get("reference") == entry.get("reference")
            params = offline.call_args.kwargs["params"]
            assert params["latitude"] == entry["latitude"]
            assert params["longitude"] == entry["longitude"]
            assert params.get("elevation") == entry.get("elevation")


@pytest.mark.parametrize("name,expected", [
    ("  PLAYA   DE  LAS TERESITAS ", "Playa de Las Teresitas"),
    ("el medano", "El Médano"), ("El Teide", "Pico del Teide"),
    ("La Tejita", "Playa de La Tejita"), ("Anaga", "Parque Rural de Anaga"),
    ("Iglesia de la Concepcion en La Orotava", "Iglesia de la Concepción de La Orotava"),
])
def test_location_resolution(offline, name, expected):
    offline.side_effect = httpx.ReadTimeout("offline")
    result = weather.get_weather(json.dumps({"location": name, "date": "2026-12-29"}))
    assert result["location"] == expected
    offline.assert_called_once()


@pytest.mark.parametrize("name,hint", [
    ("Iglesia de la Concepción", "La Orotava"), ("Isla Baja", "Garachico"),
    ("TF24", "La Esperanza"), ("Madrid", "lugar concreto"),
])
def test_ambiguous_or_unknown_place(offline, name, hint):
    result = weather.get_weather(json.dumps({"location": name, "date": "2026-12-29"}))
    assert hint in result["error"]
    offline.assert_not_called()


def test_teide_points_are_distinct():
    locations, _, _ = catalog.load_catalog(catalog.CATALOG)
    assert locations["Pico del Teide"]["elevation"] == 3715
    assert len({locations[n]["latitude"] for n in (
        "Pico del Teide", "Parque Nacional del Teide",
        "Estación inferior del Teleférico del Teide", "Estación superior del Teleférico del Teide",
    )}) == 4


@pytest.mark.parametrize("content", [None, "{", '{"locations":{"X":{"latitude":0,"longitude":0}}}'])
def test_unavailable_catalog(offline, monkeypatch, tmp_path, content):
    path = tmp_path / "locations.json"
    if content is not None:
        path.write_text(content)
    monkeypatch.setattr(catalog, "CATALOG", path)
    result = weather.get_weather('{"location":"Masca","date":"2026-12-29"}')
    assert "Catálogo" in result["error"]
    offline.assert_not_called()


@pytest.mark.parametrize("value", ["20261230", "2026-W53-3", "30/12/2026", "mañana",
                                   "2026-12-30T00:00:00", 1798588800])
def test_only_iso_calendar_dates(offline, value):
    result = weather.get_weather(json.dumps({"location": "Adeje", "date": value}))
    assert "error" in result
    offline.assert_not_called()
