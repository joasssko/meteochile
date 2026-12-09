"""Serve the MeteoChile Lovelace card and load it in the frontend."""
from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD_FILENAME = "meteochile-card.js"
CARD_URL = f"/{DOMAIN}/{CARD_FILENAME}"
CARD_PATH = Path(__file__).parent / "www" / CARD_FILENAME


async def async_register_card(hass: HomeAssistant) -> None:
    """Serve the card and add it to every frontend page.

    Skipped when the http or frontend integrations are not loaded (tests,
    minimal installs): the rest of the integration works without the card.
    """
    if hass.http is None or "frontend" not in hass.config.components:
        _LOGGER.debug("Frontend not loaded; the MeteoChile card is not registered")
        return

    # Imported here: both are after_dependencies, not hard dependencies.
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    integration = await async_get_integration(hass, DOMAIN)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_PATH), True)]
    )
    # The version busts the browser cache after each update.
    add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
