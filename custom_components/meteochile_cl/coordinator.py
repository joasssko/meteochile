"""Data update coordinators for MeteoChile."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import MeteoChileAuthError, MeteoChileError, PublicClient, async_fetch_station
from .const import (
    CONF_EMAIL,
    CONF_SCAN_INTERVAL,
    CONF_STATION_ID,
    CONF_TOKEN,
    DEFAULT_STATION_SCAN_MINUTES,
    DOMAIN,
    FORECAST_INTERVAL,
    OBSERVATION_INTERVAL,
)
from .parser import CityForecast, Observation, UVForecast

_LOGGER = logging.getLogger(__name__)


def to_float(value: Any) -> float | None:
    """Convert the API's string numbers; None for null or invalid."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_moment(value: Any, tz: Any) -> datetime | None:
    """Parse ``YYYY-mm-dd HH:MM:SS`` in the given time zone."""
    if not value:
        return None
    try:
        return datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S").replace(tzinfo=tz)
    except ValueError:
        return None


# ---------------------------------------------------------------- station (EMA)


@dataclass(slots=True)
class StationData:
    """Processed response of getEmaResumenDiario."""

    station_id: str
    name: str
    latitude: float | None
    longitude: float | None
    altitude: float | None
    values: dict[str, Any]
    measured_at: datetime | None
    delay: int | None
    stale: bool
    out_of_service: bool
    rain_sums: dict[int, float | None] = field(default_factory=dict)
    temp_max_today: float | None = None
    temp_min_today: float | None = None
    gust_max_today: float | None = None
    temp_max_6h: float | None = None
    temp_min_6h: float | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    def value(self, key: str) -> float | None:
        """Numeric value of ``valoresMasRecientes``."""
        return to_float(self.values.get(key))

    @property
    def wind_gust(self) -> float | None:
        """Strongest recent gust available, in knots."""
        for key in (
            "fuerzaDelViento01MinutosMax",
            "fuerzaDelViento02MinutosMax",
            "fuerzaDelViento10MinutosMax",
        ):
            if (gust := self.value(key)) is not None:
                return gust
        return None


type StationConfigEntry = ConfigEntry[StationCoordinator]


class StationCoordinator(DataUpdateCoordinator[StationData]):
    """Fetch one automatic station from the Climatología API."""

    config_entry: StationConfigEntry

    def __init__(self, hass: HomeAssistant, entry: StationConfigEntry) -> None:
        minutes = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_STATION_SCAN_MINUTES)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} station {entry.data[CONF_STATION_ID]}",
            update_interval=timedelta(minutes=minutes),
        )
        self.station_id: str = entry.data[CONF_STATION_ID]
        self._session = async_get_clientsession(hass)
        self._tz = dt_util.get_default_time_zone()
        self._day: date | None = None
        self._run_max: float | None = None
        self._run_min: float | None = None

    async def _async_update_data(self) -> StationData:
        data = self.config_entry.data
        try:
            raw = await async_fetch_station(
                self._session, self.station_id, data[CONF_EMAIL], data[CONF_TOKEN]
            )
        except MeteoChileAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except MeteoChileError as err:
            raise UpdateFailed(f"Error communicating with API: {err}") from err
        return self._process(raw)

    def _process(self, raw: dict[str, Any]) -> StationData:
        station = raw.get("datosEstacion") or {}
        datos = raw.get("datos") or {}
        values = datos.get("valoresMasRecientes") or {}

        measured = parse_moment(values.get("momento"), timezone.utc)
        today = dt_util.now(self._tz).date()

        # Extremes: their "momento" is local (Chile) time and the days of the
        # API are UTC days, so keep only the extremes measured today (local).
        maxima: list[float] = []
        minima: list[float] = []
        gusts: list[float] = []

        def collect(item: Any, target: list[float], key: str = "valor") -> None:
            if not isinstance(item, dict):
                return
            moment = parse_moment(item.get("momento"), self._tz)
            number = to_float(item.get(key))
            if moment is not None and number is not None and moment.date() == today:
                target.append(number)

        for day in (datos.get("temperaturaExtremas") or {}).values():
            if isinstance(day, dict):
                collect(day.get("maxima"), maxima)
                collect(day.get("minima"), minima)
        for day in (datos.get("vientoMaxino") or datos.get("vientoMaximo") or {}).values():
            if isinstance(day, dict):
                collect(day.get("maxima"), gusts, "intensidad")
        six = datos.get("extremas6Horas") or {}
        temp6 = six.get("temperatura") or {}
        collect(temp6.get("maxima"), maxima)
        collect(temp6.get("minima"), minima)
        collect((six.get("viento") or {}).get("maxima"), gusts, "intensidad")

        # Keep a running max/min of the current readings for the local day.
        if self._day != today:
            self._day, self._run_max, self._run_min = today, None, None
        current = to_float(values.get("temperatura"))
        if current is not None and measured is not None and dt_util.as_local(measured).date() == today:
            self._run_max = current if self._run_max is None else max(self._run_max, current)
            self._run_min = current if self._run_min is None else min(self._run_min, current)
        if self._run_max is not None:
            maxima.append(self._run_max)
        if self._run_min is not None:
            minima.append(self._run_min)

        rain_sums: dict[int, float | None] = {}
        for minutes, item in (datos.get("aguaCaidaSumasParciales") or {}).items():
            try:
                rain_sums[int(minutes)] = to_float((item or {}).get("valor"))
            except (TypeError, ValueError):
                continue

        delay = values.get("atraso")
        return StationData(
            station_id=self.station_id,
            name=str(station.get("nombreEstacion") or self.station_id).strip(),
            latitude=to_float(station.get("latitud")),
            longitude=to_float(station.get("longitud")),
            altitude=to_float(station.get("altura")),
            values=values,
            measured_at=measured,
            delay=int(delay) if isinstance(delay, (int, float)) else None,
            stale=bool(values.get("desactualizada")),
            out_of_service=bool(values.get("fueraDeServicio")),
            rain_sums=rain_sums,
            temp_max_today=max(maxima) if maxima else None,
            temp_min_today=min(minima) if minima else None,
            gust_max_today=max(gusts) if gusts else None,
            temp_max_6h=to_float((temp6.get("maxima") or {}).get("valor")),
            temp_min_6h=to_float((temp6.get("minima") or {}).get("valor")),
            raw=raw,
        )


# ------------------------------------------------------------- public files


@dataclass(slots=True)
class PublicData:
    """Forecast, UV and aerodrome observations for every city."""

    forecasts: dict[str, CityForecast]
    uv: dict[str, UVForecast]
    observations: dict[str, Observation]
    observations_updated: str | None


class PublicCoordinator(DataUpdateCoordinator[PublicData]):
    """Shared by every city entry: the files cover the whole country.

    Observations are refreshed every 10 minutes, the forecast every 30.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=None,
            name=f"{DOMAIN} public data",
            update_interval=OBSERVATION_INTERVAL,
        )
        self.client = PublicClient(async_get_clientsession(hass))
        self.entries: set[str] = set()
        self._forecast_at: float | None = None

    def _forecast_due(self) -> bool:
        return (
            self.data is None
            or self._forecast_at is None
            or time.monotonic() - self._forecast_at >= FORECAST_INTERVAL.total_seconds()
        )

    async def _async_update_data(self) -> PublicData:
        previous = self.data
        if self._forecast_due():
            try:
                forecasts, uv = await self.client.async_get_forecast()
                self._forecast_at = time.monotonic()
            except MeteoChileError as err:
                if previous is None:
                    raise UpdateFailed(str(err)) from err
                _LOGGER.debug("Forecast not available, keeping the previous one: %s", err)
                forecasts, uv = previous.forecasts, previous.uv
        else:
            forecasts, uv = previous.forecasts, previous.uv

        try:
            observations, updated = await self.client.async_get_observations()
        except MeteoChileError as err:
            _LOGGER.debug("Observations not available: %s", err)
            observations = previous.observations if previous else {}
            updated = previous.observations_updated if previous else None
        return PublicData(forecasts, uv, observations, updated)
