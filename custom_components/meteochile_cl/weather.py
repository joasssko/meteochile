"""Weather entity: current conditions plus the MeteoChile forecast of a city."""
from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.weather import (
    ATTR_CONDITION_CLEAR_NIGHT,
    ATTR_CONDITION_SUNNY,
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.const import (
    UnitOfLength,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.sun import is_up
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import SpeedConverter

from . import CityRuntime, MeteoChileConfigEntry, get_station_coordinator
from .conditions import icon_to_condition, worst
from .const import ATTRIBUTION, DOMAIN, MANUFACTURER, OBSERVATION_STATIONS
from .coordinator import PublicCoordinator, StationCoordinator, StationData
from .parser import CityForecast, DayForecast, Observation

# Indexes of the four periods of a forecast day.
MADRUGADA, MANANA, TARDE, NOCHE = range(4)
PERIOD_KEYS = ("madrugada", "manana", "tarde", "noche")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeteoChileConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the weather entity of a city."""
    runtime: CityRuntime = entry.runtime_data
    async_add_entities([MeteoChileWeather(runtime, entry)])


def city_device(entry: MeteoChileConfigEntry, runtime: CityRuntime) -> DeviceInfo:
    """Device shared by the entities of a city."""
    return DeviceInfo(
        identifiers={(DOMAIN, f"city_{runtime.city_id}")},
        name=entry.title,
        manufacturer=MANUFACTURER,
        model="Pronóstico",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://www.meteochile.gob.cl/PortalDMC-web/index.xhtml",
    )


def _period(day: DayForecast, idx: int) -> str | None:
    return icon_to_condition(day.icons[idx]) if idx < len(day.icons) else None


def _text(day: DayForecast, idx: int) -> str:
    return day.texts[idx] if idx < len(day.texts) else ""


class MeteoChileWeather(CoordinatorEntity[PublicCoordinator], WeatherEntity):
    """Weather of a forecast city."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True
    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_visibility_unit = UnitOfLength.KILOMETERS
    _attr_native_wind_speed_unit = UnitOfSpeed.KILOMETERS_PER_HOUR
    _attr_supported_features = (
        WeatherEntityFeature.FORECAST_DAILY | WeatherEntityFeature.FORECAST_TWICE_DAILY
    )

    def __init__(self, runtime: CityRuntime, entry: MeteoChileConfigEntry) -> None:
        super().__init__(runtime.public)
        self._runtime = runtime
        self._attr_unique_id = f"city_{runtime.city_id}"
        self._attr_device_info = city_device(entry, runtime)
        self._station_unsub: Callable[[], None] | None = None

    # ----------------------------------------------------------- plumbing

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self._subscribe_station()
        self.async_on_remove(self._unsubscribe_station)

    def _subscribe_station(self) -> None:
        """Follow the linked station; it may load after this entity."""
        if self._station_unsub is not None or not self._runtime.linked_station:
            return
        station = get_station_coordinator(self.hass, self._runtime.linked_station)
        if station is not None:
            self._station_unsub = station.async_add_listener(self._handle_station_update)

    def _unsubscribe_station(self) -> None:
        if self._station_unsub is not None:
            self._station_unsub()
            self._station_unsub = None

    @callback
    def _handle_station_update(self) -> None:
        self.async_write_ha_state()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._subscribe_station()
        super()._handle_coordinator_update()
        self.hass.async_create_task(self.async_update_listeners(None))

    @property
    def _city(self) -> CityForecast | None:
        data = self.coordinator.data
        return data.forecasts.get(self._runtime.city_id) if data else None

    @property
    def _station(self) -> StationData | None:
        """Linked EMA station, only while its data is current."""
        coordinator: StationCoordinator | None = get_station_coordinator(
            self.hass, self._runtime.linked_station
        )
        if coordinator is None or not coordinator.last_update_success:
            return None
        data = coordinator.data
        if data is None or data.stale or data.out_of_service:
            return None
        return data

    @property
    def _observation(self) -> Observation | None:
        data = self.coordinator.data
        code = self._runtime.observation_station
        return data.observations.get(code) if data and code else None

    @property
    def available(self) -> bool:
        return super().available and self._city is not None

    # ------------------------------------------------------ current values

    @property
    def condition(self) -> str | None:
        observation = self._observation
        condition = icon_to_condition(observation.icon) if observation else None
        if condition is None and (city := self._city):
            condition = icon_to_condition(city.rest_of_day_icon)
        if condition in (ATTR_CONDITION_SUNNY, ATTR_CONDITION_CLEAR_NIGHT):
            return ATTR_CONDITION_SUNNY if is_up(self.hass) else ATTR_CONDITION_CLEAR_NIGHT
        return condition

    @property
    def native_temperature(self) -> float | None:
        if (station := self._station) and (value := station.value("temperatura")) is not None:
            return round(value, 1)
        observation = self._observation
        return observation.temperature if observation else None

    @property
    def native_dew_point(self) -> float | None:
        station = self._station
        value = station.value("puntoDeRocio") if station else None
        return round(value, 1) if value is not None else None

    @property
    def humidity(self) -> float | None:
        if (station := self._station) and (value := station.value("humedadRelativa")) is not None:
            return round(value)
        observation = self._observation
        return observation.humidity if observation else None

    @property
    def native_pressure(self) -> float | None:
        station = self._station
        value = station.value("presionNivelDelMar") if station else None
        return round(value, 1) if value is not None else None

    def _knots(self, value: float | None) -> float | None:
        if value is None:
            return None
        return round(
            SpeedConverter.convert(value, UnitOfSpeed.KNOTS, UnitOfSpeed.KILOMETERS_PER_HOUR), 1
        )

    @property
    def native_wind_speed(self) -> float | None:
        if station := self._station:
            return self._knots(station.value("fuerzaDelVientoPromedio10Minutos"))
        observation = self._observation
        return observation.wind_speed if observation else None

    @property
    def native_wind_gust_speed(self) -> float | None:
        station = self._station
        return self._knots(station.wind_gust) if station else None

    @property
    def wind_bearing(self) -> float | None:
        if station := self._station:
            value = station.value("direccionDelVientoPromedio10Minutos")
            return round(value) if value is not None else None
        observation = self._observation
        return observation.wind_bearing if observation else None

    @property
    def native_visibility(self) -> float | None:
        observation = self._observation
        return observation.visibility if observation else None

    @property
    def uv_index(self) -> float | None:
        data = self.coordinator.data
        uv = data.uv.get(self._runtime.city_id) if data else None
        if uv is None or uv.date != dt_util.now().date().isoformat():
            return None
        return uv.index

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        city = self._city
        attrs: dict[str, Any] = {}
        if city:
            attrs["rest_of_day"] = city.rest_of_day_text
            attrs["forecast_issued"] = city.issued
            if (periods := self._day_periods(city)) is not None:
                attrs["day_periods"] = periods
        data = self.coordinator.data
        uv = data.uv.get(self._runtime.city_id) if data else None
        if uv is not None and uv.date == dt_util.now().date().isoformat():
            attrs["uv_category"] = uv.category
        if observation := self._observation:
            attrs["observation_station"] = observation.code
            attrs["observation_station_name"] = OBSERVATION_STATIONS.get(
                observation.code, observation.code
            )
            attrs["observation_time"] = observation.time
            attrs["observation_description"] = observation.description
        if station := self._station:
            attrs["station"] = station.name
            attrs["station_measured_at"] = (
                station.measured_at.isoformat() if station.measured_at else None
            )
        return attrs

    def _day_periods(self, city: CityForecast) -> dict[str, Any] | None:
        """The four periods of today (or the first forecast day still ahead)."""
        base = self._base(city).date()
        today = dt_util.now().date()
        for offset, day in enumerate(city.days):
            when: date = base + timedelta(days=offset)
            if when < today or len(day.icons) < 4:
                continue
            return {
                "date": when.isoformat(),
                "temp_max": day.temp_max,
                "temp_min": day.temp_min,
                "periods": [
                    {"period": key, "condition": _period(day, idx), "text": _text(day, idx)}
                    for idx, key in enumerate(PERIOD_KEYS)
                ],
            }
        return None

    # ------------------------------------------------------------ forecast

    def _base(self, city: CityForecast) -> datetime:
        tz = dt_util.get_default_time_zone()
        try:
            return datetime.strptime(city.base_date, "%Y-%m-%d").replace(tzinfo=tz)
        except ValueError:
            return dt_util.start_of_local_day() + timedelta(days=1)

    async def async_forecast_daily(self) -> list[Forecast] | None:
        city = self._city
        if city is None:
            return None
        base = self._base(city)
        result: list[Forecast] = []
        for offset, day in enumerate(city.days):
            if day.temp_max is None and day.temp_min is None:
                continue
            forecast = Forecast(
                datetime=(base + timedelta(days=offset)).isoformat(),
                condition=worst(_period(day, i) for i in range(len(day.icons))),
                native_temperature=day.temp_max,
                native_templow=day.temp_min,
            )
            if text := " / ".join(t for t in day.texts if t):
                forecast["detailed_description"] = text
            result.append(forecast)
        return result

    async def async_forecast_twice_daily(self) -> list[Forecast] | None:
        """Day = morning and afternoon; night = night and the next dawn."""
        city = self._city
        if city is None:
            return None
        base = self._base(city)
        result: list[Forecast] = []
        for offset, day in enumerate(city.days):
            start = base + timedelta(days=offset)
            nxt = city.days[offset + 1] if offset + 1 < len(city.days) else None
            if len(day.icons) < 4:
                # Days 6 and 7 only bring one icon for the whole day.
                if day.temp_max is not None:
                    result.append(
                        Forecast(
                            datetime=(start + timedelta(hours=6)).isoformat(),
                            is_daytime=True,
                            condition=worst(_period(day, i) for i in range(len(day.icons))),
                            native_temperature=day.temp_max,
                        )
                    )
                continue

            day_text = " / ".join(t for t in (_text(day, MANANA), _text(day, TARDE)) if t)
            result.append(
                Forecast(
                    datetime=(start + timedelta(hours=6)).isoformat(),
                    is_daytime=True,
                    condition=worst((_period(day, MANANA), _period(day, TARDE))),
                    native_temperature=day.temp_max,
                    detailed_description=day_text or None,
                )
            )
            night_parts = [_period(day, NOCHE)]
            night_texts = [_text(day, NOCHE)]
            if nxt is not None and len(nxt.icons) >= 4:
                night_parts.append(_period(nxt, MADRUGADA))
                night_texts.append(_text(nxt, MADRUGADA))
            result.append(
                Forecast(
                    datetime=(start + timedelta(hours=18)).isoformat(),
                    is_daytime=False,
                    condition=worst(night_parts),
                    # The night's low is the next day's minimum (at dawn).
                    native_temperature=nxt.temp_min if nxt else None,
                    detailed_description=" / ".join(t for t in night_texts if t) or None,
                )
            )
        return result
