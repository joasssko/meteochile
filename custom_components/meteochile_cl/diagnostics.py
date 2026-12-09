"""Diagnostics with the email and token redacted."""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import CityRuntime, MeteoChileConfigEntry
from .const import CONF_EMAIL, CONF_TOKEN

TO_REDACT = {CONF_EMAIL, CONF_TOKEN, "usuario"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: MeteoChileConfigEntry
) -> dict[str, Any]:
    """Return the entry configuration and the latest data."""
    result: dict[str, Any] = {
        "entry": {
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        }
    }
    runtime = entry.runtime_data
    if isinstance(runtime, CityRuntime):
        data = runtime.public.data
        city = data.forecasts.get(runtime.city_id) if data else None
        result["city"] = asdict(city) if city else None
        result["uv"] = asdict(uv) if data and (uv := data.uv.get(runtime.city_id)) else None
        observation = (
            data.observations.get(runtime.observation_station)
            if data and runtime.observation_station
            else None
        )
        result["observation"] = asdict(observation) if observation else None
        result["observations_updated"] = data.observations_updated if data else None
        result["linked_station"] = runtime.linked_station
    else:
        data = runtime.data
        result["last_update_success"] = runtime.last_update_success
        result["station"] = async_redact_data(data.raw, TO_REDACT) if data else None
    return result
