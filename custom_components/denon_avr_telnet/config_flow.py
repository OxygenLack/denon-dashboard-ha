"""Config flow for Denon AVR Telnet."""
from __future__ import annotations

import logging
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api_client import DenonDashboardClient
from .const import CONF_API_URL, CONF_NAME, DEFAULT_API_URL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class DenonAvrTelnetConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle config flow for Denon AVR Telnet."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            api_url = user_input[CONF_API_URL].rstrip("/")

            # Test connection
            session = async_get_clientsession(self.hass, verify_ssl=False)
            client = DenonDashboardClient(api_url, session)
            device = await client.get_device()

            if device is None:
                errors["base"] = "cannot_connect"
            else:
                name = device.get("device_name", "Denon AVR")
                await self.async_set_unique_id(f"denon_dashboard_{api_url}")
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_API_URL: api_url,
                        CONF_NAME: name,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_URL, default=DEFAULT_API_URL): str,
                }
            ),
            errors=errors,
        )
