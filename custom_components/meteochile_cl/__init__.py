"""MeteoChile: stations (EMA network) and forecasts of the Chilean weather service."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .card import async_register_card

from .const import (
    CONF_CITY_ID,
    CONF_ENTRY_TYPE,
    CONF_LINKED_STATION,
    CONF_OBSERVATION_STATION,
    DOMAIN,
    ENTRY_TYPE_CITY,
    NO_STATION,
)
from .coordinator import PublicCoordinator, StationCoordinator

STATION_PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]
CITY_PLATFORMS: list[Platform] = [Platform.WEATHER, Platform.SENSOR]

_PUBLIC = "public"

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


@dataclass(slots=True)
class CityRuntime:
    """Runtime data of a city entry."""

    public: PublicCoordinator
    city_id: str
    linked_station: str | None
    observation_station: str | None


type MeteoChileConfigEntry = ConfigEntry[StationCoordinator | CityRuntime]


def is_city(entry: ConfigEntry) -> bool:
    """Whether the entry is a forecast city (otherwise it is a station)."""
    return entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_CITY


def _platforms(entry: ConfigEntry) -> list[Platform]:
    return CITY_PLATFORMS if is_city(entry) else STATION_PLATFORMS


def get_station_coordinator(hass: HomeAssistant, entry_id: str | None) -> StationCoordinator | None:
    """Coordinator of a loaded station entry, if any."""
    if not entry_id:
        return None
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None or entry.state is not ConfigEntryState.LOADED:
        return None
    runtime = getattr(entry, "runtime_data", None)
    return runtime if isinstance(runtime, StationCoordinator) else None


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the Lovelace card once, when Home Assistant loads the integration."""
    await async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MeteoChileConfigEntry) -> bool:
    """Set up a station or a city."""
    if is_city(entry):
        domain_data = hass.data.setdefault(DOMAIN, {})
        public: PublicCoordinator | None = domain_data.get(_PUBLIC)
        if public is None:
            public = domain_data[_PUBLIC] = PublicCoordinator(hass)
        if public.data is None:
            await public.async_refresh()
            if not public.last_update_success:
                raise ConfigEntryNotReady("MeteoChile forecast not available")
        public.entries.add(entry.entry_id)

        options = {**entry.data, **entry.options}
        linked = options.get(CONF_LINKED_STATION)
        observation = options.get(CONF_OBSERVATION_STATION)
        entry.runtime_data = CityRuntime(
            public=public,
            city_id=entry.data[CONF_CITY_ID],
            linked_station=None if linked in (None, NO_STATION) else linked,
            observation_station=None if observation in (None, NO_STATION) else observation,
        )
    else:
        coordinator = StationCoordinator(hass, entry)
        await coordinator.async_config_entry_first_refresh()
        entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, _platforms(entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MeteoChileConfigEntry) -> bool:
    """Unload a station or a city."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, _platforms(entry))
    if unloaded and is_city(entry):
        domain_data = hass.data.get(DOMAIN, {})
        public: PublicCoordinator | None = domain_data.get(_PUBLIC)
        if public is not None:
            public.entries.discard(entry.entry_id)
            if not public.entries:
                await public.async_shutdown()
                domain_data.pop(_PUBLIC, None)
    return unloaded

