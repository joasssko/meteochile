"""Clients for the MeteoChile station API and the public forecast files."""
from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import REQUEST_TIMEOUT, URL_EMA, URL_FORECAST, URL_OBSERVATIONS, URL_UV
from .parser import (
    CityForecast,
    Observation,
    UVForecast,
    decode,
    parse_forecast,
    parse_observations,
    parse_uv,
)

_HEADERS = {"Referer": "https://www.meteochile.gob.cl/"}


class MeteoChileError(Exception):
    """The data could not be fetched or read.

    Messages never include URLs, so tokens and emails stay out of the log.
    """


class MeteoChileAuthError(MeteoChileError):
    """The station API rejected the email or token."""


class MeteoChileStationError(MeteoChileError):
    """The station API answered without data for the station."""


async def async_fetch_text(session: aiohttp.ClientSession, url: str) -> str:
    """Download a public file."""
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with session.get(url, headers=_HEADERS) as response:
                if response.status >= 400:
                    raise MeteoChileError(f"HTTP {response.status}")
                return decode(await response.read())
    except TimeoutError as err:
        raise MeteoChileError("Timeout") from err
    except aiohttp.ClientError as err:
        raise MeteoChileError(type(err).__name__) from err


async def async_fetch_station(
    session: aiohttp.ClientSession, station_id: str, email: str, token: str
) -> dict[str, Any]:
    """Fetch the daily summary of an automatic station (EMA)."""
    url = URL_EMA.format(station_id=station_id)
    params = {"usuario": email, "token": token}
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with session.get(url, params=params) as response:
                if response.status >= 400:
                    raise MeteoChileError(f"HTTP {response.status}")
                data = await response.json(content_type=None)
    except TimeoutError as err:
        raise MeteoChileError("Timeout") from err
    except aiohttp.ClientError as err:
        raise MeteoChileError(type(err).__name__) from err
    except ValueError as err:
        raise MeteoChileError("Invalid JSON response") from err

    if not isinstance(data, dict):
        raise MeteoChileError("Unexpected response")

    station = data.get("datosEstacion")
    if not station or not station.get("nombreEstacion"):
        # Bad credentials: {"mensaje": "Token no corresponde ..."}
        # Unknown station: {"error": "Información no disponible"}
        message = str(data.get("mensaje") or "")
        if "token" in message.lower() or "usuario" in message.lower():
            raise MeteoChileAuthError(message)
        raise MeteoChileStationError(message or str(data.get("error") or "No station data"))
    return data


class PublicClient:
    """Download and parse the three public files."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def async_get_forecast(self) -> tuple[dict[str, CityForecast], dict[str, UVForecast]]:
        """Forecast (required) and UV index (optional)."""
        forecast_text, uv_text = await asyncio.gather(
            async_fetch_text(self._session, URL_FORECAST),
            async_fetch_text(self._session, URL_UV),
            return_exceptions=True,
        )
        if isinstance(forecast_text, BaseException):
            raise MeteoChileError(f"Forecast: {forecast_text}") from forecast_text
        forecasts = parse_forecast(forecast_text)
        if not forecasts:
            raise MeteoChileError("The forecast file has no cities")
        uv = {} if isinstance(uv_text, BaseException) else parse_uv(uv_text)
        return forecasts, uv

    async def async_get_observations(self) -> tuple[dict[str, Observation], str | None]:
        """Hourly observations of the aerodrome stations."""
        return parse_observations(await async_fetch_text(self._session, URL_OBSERVATIONS))
