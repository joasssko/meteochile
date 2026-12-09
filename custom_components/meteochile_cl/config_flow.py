"""Config flow for MeteoChile: automatic stations and forecast cities."""
from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    MeteoChileAuthError,
    MeteoChileError,
    MeteoChileStationError,
    PublicClient,
    async_fetch_station,
)
from .const import (
    CONF_CITY_ID,
    CONF_EMAIL,
    CONF_ENTRY_TYPE,
    CONF_LINKED_STATION,
    CONF_OBSERVATION_STATION,
    CONF_REGION,
    CONF_SCAN_INTERVAL,
    CONF_STATION_ID,
    CONF_TOKEN,
    DEFAULT_STATION_SCAN_MINUTES,
    DOMAIN,
    ENTRY_TYPE_CITY,
    ENTRY_TYPE_STATION,
    FALLBACK_CITIES,
    MAX_STATION_SCAN_MINUTES,
    MIN_STATION_SCAN_MINUTES,
    NO_STATION,
    OBSERVATION_STATIONS,
    REGIONS,
    SUGGESTED_STATION_BY_CITY,
    SUGGESTED_STATION_BY_REGION,
)
from .parser import CityForecast

_LOGGER = logging.getLogger(__name__)


def _dropdown(options: list[SelectOptionDict]) -> SelectSelector:
    return SelectSelector(SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN))


_TOKEN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
_EMAIL_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL))


async def _validate_station(
    hass: HomeAssistant, station_id: str, email: str, token: str
) -> tuple[str | None, dict[str, str]]:
    """Return the station name, or the errors to show."""
    try:
        data = await async_fetch_station(
            async_get_clientsession(hass), station_id, email, token
        )
    except MeteoChileAuthError:
        return None, {"base": "invalid_auth"}
    except MeteoChileStationError:
        return None, {CONF_STATION_ID: "invalid_station"}
    except MeteoChileError:
        return None, {"base": "cannot_connect"}
    return str(data["datosEstacion"]["nombreEstacion"]).strip(), {}


def suggested_observation_station(region: str, city_id: str) -> str:
    """Aerodrome station suggested for a forecast city."""
    return SUGGESTED_STATION_BY_CITY.get(city_id) or SUGGESTED_STATION_BY_REGION.get(
        region, NO_STATION
    )


def _observation_options() -> list[SelectOptionDict]:
    options = [
        SelectOptionDict(value=code, label=f"{name} ({code})")
        for code, name in sorted(OBSERVATION_STATIONS.items(), key=lambda item: item[1])
    ]
    options.insert(0, SelectOptionDict(value=NO_STATION, label="—"))
    return options


def _linked_station_options(hass: HomeAssistant) -> list[SelectOptionDict]:
    options = [SelectOptionDict(value=NO_STATION, label="—")]
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_STATION:
            options.append(SelectOptionDict(value=entry.entry_id, label=entry.title))
    return options


def _city_station_schema(
    hass: HomeAssistant, observation: str, linked: str
) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_OBSERVATION_STATION, default=observation): _dropdown(
                _observation_options()
            ),
            vol.Required(CONF_LINKED_STATION, default=linked): _dropdown(
                _linked_station_options(hass)
            ),
        }
    )


class MeteoChileConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a station (with account) or a forecast city (no account)."""

    VERSION = 1

    def __init__(self) -> None:
        self._cities: dict[str, CityForecast] = {}
        self._region: str | None = None
        self._city_id: str | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> MeteoChileOptionsFlow:
        """Options for stations and cities."""
        return MeteoChileOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose what to add."""
        return self.async_show_menu(step_id="user", menu_options=["station", "city"])

    # ------------------------------------------------------------- station

    async def async_step_station(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Automatic station of the EMA network (needs an account)."""
        errors: dict[str, str] = {}
        if user_input is not None:
            station_id = user_input[CONF_STATION_ID].strip()
            email = user_input[CONF_EMAIL].strip()
            token = user_input[CONF_TOKEN].strip()
            await self.async_set_unique_id(f"station_{station_id}")
            self._abort_if_unique_id_configured()
            name, errors = await _validate_station(self.hass, station_id, email, token)
            if not errors:
                return self.async_create_entry(
                    title=f"{name} ({station_id})",
                    data={
                        CONF_ENTRY_TYPE: ENTRY_TYPE_STATION,
                        CONF_STATION_ID: station_id,
                        CONF_EMAIL: email,
                        CONF_TOKEN: token,
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_STATION_ID): str,
                vol.Required(CONF_EMAIL): _EMAIL_SELECTOR,
                vol.Required(CONF_TOKEN): _TOKEN_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="station",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """The token stopped working."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the email and token again."""
        entry = self._get_reauth_entry()
        return await self._async_credentials_step("reauth_confirm", entry, user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the email or token of a station."""
        entry = self._get_reconfigure_entry()
        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_CITY:
            return self.async_abort(reason="reconfigure_city")
        return await self._async_credentials_step("reconfigure", entry, user_input)

    async def _async_credentials_step(
        self, step_id: str, entry: ConfigEntry, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL].strip()
            token = user_input[CONF_TOKEN].strip()
            _, errors = await _validate_station(
                self.hass, entry.data[CONF_STATION_ID], email, token
            )
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_EMAIL: email, CONF_TOKEN: token}
                )
        schema = vol.Schema(
            {
                vol.Required(CONF_EMAIL, default=entry.data.get(CONF_EMAIL, "")): _EMAIL_SELECTOR,
                vol.Required(CONF_TOKEN): _TOKEN_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id=step_id,
            data_schema=schema,
            errors=errors,
            description_placeholders={"station": entry.title},
        )

    # ---------------------------------------------------------------- city

    async def _async_load_cities(self) -> dict[str, CityForecast]:
        if not self._cities:
            try:
                self._cities, _ = await PublicClient(
                    async_get_clientsession(self.hass)
                ).async_get_forecast()
            except MeteoChileError as err:
                _LOGGER.warning("Could not load the city list: %s", err)
        return self._cities

    async def async_step_city(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Forecast city: first the region."""
        cities = await self._async_load_cities()
        if not cities:
            return self.async_abort(reason="cannot_connect")
        if user_input is not None:
            self._region = user_input[CONF_REGION]
            return await self.async_step_city_select()

        present = {city.region for city in cities.values()}
        options = [
            SelectOptionDict(value=code, label=name)
            for code, name in REGIONS.items()
            if code in present
        ]
        return self.async_show_form(
            step_id="city",
            data_schema=vol.Schema({vol.Required(CONF_REGION): _dropdown(options)}),
        )

    async def async_step_city_select(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Then the city of that region."""
        if user_input is not None:
            self._city_id = user_input[CONF_CITY_ID]
            await self.async_set_unique_id(f"city_{self._city_id}")
            self._abort_if_unique_id_configured()
            return await self.async_step_city_station()

        options = [
            SelectOptionDict(value=city.city_id, label=city.name)
            for city in self._cities.values()
            if city.region == self._region
        ]
        return self.async_show_form(
            step_id="city_select",
            data_schema=vol.Schema({vol.Required(CONF_CITY_ID): _dropdown(options)}),
        )

    async def async_step_city_station(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Stations for the current conditions."""
        assert self._city_id is not None and self._region is not None
        city = self._cities.get(self._city_id)
        name = city.name if city else FALLBACK_CITIES.get(self._city_id, self._city_id)
        if user_input is not None:
            return self.async_create_entry(
                title=name,
                data={
                    CONF_ENTRY_TYPE: ENTRY_TYPE_CITY,
                    CONF_CITY_ID: self._city_id,
                    CONF_REGION: self._region,
                },
                options={
                    CONF_OBSERVATION_STATION: user_input[CONF_OBSERVATION_STATION],
                    CONF_LINKED_STATION: user_input[CONF_LINKED_STATION],
                },
            )
        return self.async_show_form(
            step_id="city_station",
            data_schema=_city_station_schema(
                self.hass,
                suggested_observation_station(self._region, self._city_id),
                NO_STATION,
            ),
            description_placeholders={"city": name},
        )


class MeteoChileOptionsFlow(OptionsFlowWithReload):
    """Update interval for stations; linked stations for cities."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the options of the entry type."""
        entry = self.config_entry
        if user_input is not None:
            if CONF_SCAN_INTERVAL in user_input:
                user_input[CONF_SCAN_INTERVAL] = int(user_input[CONF_SCAN_INTERVAL])
            return self.async_create_entry(data=user_input)

        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_CITY:
            schema = _city_station_schema(
                self.hass,
                entry.options.get(
                    CONF_OBSERVATION_STATION,
                    suggested_observation_station(
                        entry.data.get(CONF_REGION, ""), entry.data[CONF_CITY_ID]
                    ),
                ),
                entry.options.get(CONF_LINKED_STATION, NO_STATION),
            )
        else:
            schema = vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_STATION_SCAN_MINUTES),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_STATION_SCAN_MINUTES,
                            max=MAX_STATION_SCAN_MINUTES,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="min",
                        )
                    ),
                }
            )
        return self.async_show_form(step_id="init", data_schema=schema)
