"""Sensors: EMA station measurements and city forecast extras (UV, texts)."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    DEGREE,
    PERCENTAGE,
    UV_INDEX,
    EntityCategory,
    UnitOfIrradiance,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import CityRuntime, MeteoChileConfigEntry, is_city
from .const import ATTRIBUTION, DOMAIN, MANUFACTURER
from .coordinator import PublicCoordinator, StationCoordinator, StationData
from .parser import CityForecast, UVForecast
from .weather import city_device

# ------------------------------------------------------------------ station


@dataclass(frozen=True, kw_only=True)
class StationSensorDescription(SensorEntityDescription):
    """Station sensor with the function that reads its value."""

    value_fn: Callable[[StationData], Any]
    # Diagnostic sensors stay available when the station is out of service.
    always_available: bool = False


def _v(key: str) -> Callable[[StationData], float | None]:
    return lambda data: data.value(key)


def _rain(minutes: int) -> Callable[[StationData], float | None]:
    return lambda data: data.rain_sums.get(minutes)


_TEMP = {
    "device_class": SensorDeviceClass.TEMPERATURE,
    "native_unit_of_measurement": UnitOfTemperature.CELSIUS,
    "suggested_display_precision": 1,
}
_RAIN = {
    "device_class": SensorDeviceClass.PRECIPITATION,
    "native_unit_of_measurement": UnitOfPrecipitationDepth.MILLIMETERS,
    "suggested_display_precision": 1,
}
_WIND = {
    "device_class": SensorDeviceClass.WIND_SPEED,
    "native_unit_of_measurement": UnitOfSpeed.KNOTS,
    "suggested_unit_of_measurement": UnitOfSpeed.KILOMETERS_PER_HOUR,
    "suggested_display_precision": 1,
}
_BEARING = {
    "device_class": SensorDeviceClass.WIND_DIRECTION,
    "native_unit_of_measurement": DEGREE,
    "state_class": SensorStateClass.MEASUREMENT_ANGLE,
    "suggested_display_precision": 0,
}

STATION_SENSORS: tuple[StationSensorDescription, ...] = (
    StationSensorDescription(
        key="temperature", translation_key="temperature", **_TEMP,
        state_class=SensorStateClass.MEASUREMENT, value_fn=_v("temperatura"),
    ),
    StationSensorDescription(
        key="dew_point", translation_key="dew_point", **_TEMP,
        state_class=SensorStateClass.MEASUREMENT, value_fn=_v("puntoDeRocio"),
    ),
    StationSensorDescription(
        key="humidity", translation_key="humidity",
        device_class=SensorDeviceClass.HUMIDITY, native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=0,
        value_fn=_v("humedadRelativa"),
    ),
    StationSensorDescription(
        key="pressure_sea_level", translation_key="pressure_sea_level",
        device_class=SensorDeviceClass.ATMOSPHERIC_PRESSURE,
        native_unit_of_measurement=UnitOfPressure.HPA, state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1, value_fn=_v("presionNivelDelMar"),
    ),
    StationSensorDescription(
        key="pressure_station", translation_key="pressure_station",
        device_class=SensorDeviceClass.ATMOSPHERIC_PRESSURE,
        native_unit_of_measurement=UnitOfPressure.HPA, state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1, entity_registry_enabled_default=False,
        value_fn=_v("presionEstacion"),
    ),
    StationSensorDescription(
        key="wind_speed", translation_key="wind_speed", **_WIND,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_v("fuerzaDelVientoPromedio10Minutos"),
    ),
    StationSensorDescription(
        key="wind_direction", translation_key="wind_direction", **_BEARING,
        value_fn=_v("direccionDelVientoPromedio10Minutos"),
    ),
    StationSensorDescription(
        key="wind_gust", translation_key="wind_gust", **_WIND,
        state_class=SensorStateClass.MEASUREMENT, value_fn=lambda data: data.wind_gust,
    ),
    StationSensorDescription(
        key="wind_gust_max_today", translation_key="wind_gust_max_today", **_WIND,
        value_fn=lambda data: data.gust_max_today,
    ),
    StationSensorDescription(
        key="solar_radiation", translation_key="solar_radiation",
        device_class=SensorDeviceClass.IRRADIANCE,
        native_unit_of_measurement=UnitOfIrradiance.WATTS_PER_SQUARE_METER,
        state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=0,
        value_fn=_v("radiacionGlobalInst"),
    ),
    StationSensorDescription(
        key="rain_1h", translation_key="rain_1h", **_RAIN,
        state_class=SensorStateClass.MEASUREMENT, value_fn=_rain(60),
    ),
    StationSensorDescription(
        key="rain_24h", translation_key="rain_24h", **_RAIN,
        state_class=SensorStateClass.MEASUREMENT, value_fn=_rain(1440),
    ),
    StationSensorDescription(
        key="rain_72h", translation_key="rain_72h", **_RAIN,
        state_class=SensorStateClass.MEASUREMENT, entity_registry_enabled_default=False,
        value_fn=_rain(4320),
    ),
    StationSensorDescription(
        # Pluviometric day: from 12:00 UTC (9:00 or 8:00 in Chile), then resets.
        key="rain_pluviometric_day", translation_key="rain_pluviometric_day", **_RAIN,
        state_class=SensorStateClass.TOTAL_INCREASING, value_fn=_v("aguaCaida24Horas"),
    ),
    StationSensorDescription(
        key="temperature_max_today", translation_key="temperature_max_today", **_TEMP,
        value_fn=lambda data: data.temp_max_today,
    ),
    StationSensorDescription(
        key="temperature_min_today", translation_key="temperature_min_today", **_TEMP,
        value_fn=lambda data: data.temp_min_today,
    ),
    StationSensorDescription(
        key="temperature_max_6h", translation_key="temperature_max_6h", **_TEMP,
        entity_registry_enabled_default=False, value_fn=lambda data: data.temp_max_6h,
    ),
    StationSensorDescription(
        key="temperature_min_6h", translation_key="temperature_min_6h", **_TEMP,
        entity_registry_enabled_default=False, value_fn=lambda data: data.temp_min_6h,
    ),
    StationSensorDescription(
        key="last_measurement", translation_key="last_measurement",
        device_class=SensorDeviceClass.TIMESTAMP, entity_category=EntityCategory.DIAGNOSTIC,
        always_available=True, value_fn=lambda data: data.measured_at,
    ),
    StationSensorDescription(
        key="delay", translation_key="delay", device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.MINUTES, suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC, always_available=True,
        value_fn=lambda data: data.delay,
    ),
)


def station_device(coordinator: StationCoordinator) -> DeviceInfo:
    """Device of an EMA station."""
    data = coordinator.data
    return DeviceInfo(
        identifiers={(DOMAIN, f"station_{coordinator.station_id}")},
        name=data.name if data else f"Estación {coordinator.station_id}",
        manufacturer=MANUFACTURER,
        model="Estación meteorológica automática",
        serial_number=coordinator.station_id,
        configuration_url=(
            "https://climatologia.meteochile.gob.cl/application/diarioe/"
            f"graficoMeteogramaEstacion/{coordinator.station_id}"
        ),
    )


class StationSensor(CoordinatorEntity[StationCoordinator], SensorEntity):
    """A measurement of an EMA station."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True
    entity_description: StationSensorDescription

    def __init__(self, coordinator: StationCoordinator, description: StationSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"station_{coordinator.station_id}_{description.key}"
        self._attr_device_info = station_device(coordinator)

    @property
    def available(self) -> bool:
        if not super().available or self.coordinator.data is None:
            return False
        return self.entity_description.always_available or not self.coordinator.data.out_of_service

    @property
    def native_value(self) -> Any:
        value = self.entity_description.value_fn(self.coordinator.data)
        if isinstance(value, float):
            return round(value, 2)
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "temperature":
            return None
        data = self.coordinator.data
        return {"latitude": data.latitude, "longitude": data.longitude, "altitude": data.altitude}


# --------------------------------------------------------------------- city

UV_OPTIONS = ["low", "moderate", "high", "very_high", "extreme"]


@dataclass(frozen=True, kw_only=True)
class CitySensorDescription(SensorEntityDescription):
    """City sensor with the function that reads its value."""

    value_fn: Callable[[CityForecast, UVForecast | None], Any]


def _uv_today(uv: UVForecast | None) -> UVForecast | None:
    if uv is None or uv.date != dt_util.now().date().isoformat():
        return None
    return uv


def _issued(city: CityForecast, _: UVForecast | None) -> datetime | None:
    try:
        moment = datetime.strptime(city.issued, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    return moment.replace(tzinfo=dt_util.get_default_time_zone())


CITY_SENSORS: tuple[CitySensorDescription, ...] = (
    CitySensorDescription(
        key="uv_index", translation_key="uv_index", native_unit_of_measurement=UV_INDEX,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda _, uv: (u.index if (u := _uv_today(uv)) else None),
    ),
    CitySensorDescription(
        key="uv_category", translation_key="uv_category", device_class=SensorDeviceClass.ENUM,
        options=UV_OPTIONS,
        value_fn=lambda _, uv: (u.category if (u := _uv_today(uv)) else None),
    ),
    CitySensorDescription(
        key="rest_of_day", translation_key="rest_of_day",
        value_fn=lambda city, _: city.rest_of_day_text[:255] or None,
    ),
    CitySensorDescription(
        key="forecast_issued", translation_key="forecast_issued",
        device_class=SensorDeviceClass.TIMESTAMP, entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_issued,
    ),
)


class CitySensor(CoordinatorEntity[PublicCoordinator], SensorEntity):
    """Forecast extra of a city."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True
    entity_description: CitySensorDescription

    def __init__(
        self, runtime: CityRuntime, entry: MeteoChileConfigEntry, description: CitySensorDescription
    ) -> None:
        super().__init__(runtime.public)
        self.entity_description = description
        self._city_id = runtime.city_id
        self._attr_unique_id = f"city_{runtime.city_id}_{description.key}"
        self._attr_device_info = city_device(entry, runtime)

    @property
    def _city(self) -> CityForecast | None:
        data = self.coordinator.data
        return data.forecasts.get(self._city_id) if data else None

    @property
    def available(self) -> bool:
        return super().available and self._city is not None

    @property
    def native_value(self) -> Any:
        city = self._city
        if city is None:
            return None
        uv = self.coordinator.data.uv.get(self._city_id)
        return self.entity_description.value_fn(city, uv)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key == "uv_index" and (uv := self.coordinator.data.uv.get(self._city_id)):
            return {"range": uv.raw, "date": uv.date}
        if self.entity_description.key == "rest_of_day" and (city := self._city):
            return {"text": city.rest_of_day_text, "summary": city.summary}
        return None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeteoChileConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors of a station or a city."""
    if is_city(entry):
        runtime: CityRuntime = entry.runtime_data
        async_add_entities(CitySensor(runtime, entry, desc) for desc in CITY_SENSORS)
    else:
        coordinator: StationCoordinator = entry.runtime_data
        async_add_entities(StationSensor(coordinator, desc) for desc in STATION_SENSORS)
