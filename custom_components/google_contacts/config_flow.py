"""Config flow: OAuth with the user's own Google client, options for groups and photos."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import SOURCE_REAUTH, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_TOKEN
from homeassistant.core import callback
from homeassistant.helpers import aiohttp_client, config_entry_oauth2_flow
from homeassistant.helpers.selector import SelectOptionDict, SelectSelector, SelectSelectorConfig, SelectSelectorMode

from .const import CONF_GROUPS, CONF_PHOTO_ONLY, DOMAIN, OAUTH2_SCOPES, USERINFO_URL


class OAuth2FlowHandler(config_entry_oauth2_flow.AbstractOAuth2FlowHandler, domain=DOMAIN):
    DOMAIN = DOMAIN

    @property
    def logger(self) -> logging.Logger:
        return logging.getLogger(__name__)

    @property
    def extra_authorize_data(self) -> dict[str, Any]:
        return {"scope": " ".join(OAUTH2_SCOPES), "access_type": "offline", "prompt": "consent"}

    async def async_oauth_create_entry(self, data: dict[str, Any]) -> ConfigFlowResult:
        # Google lets the user untick single permissions; without the contacts permission nothing works
        if OAUTH2_SCOPES[0] not in str(data[CONF_TOKEN].get("scope") or ""):
            return self.async_abort(reason="missing_contacts_scope")
        web = aiohttp_client.async_get_clientsession(self.hass)
        try:
            async with web.get(USERINFO_URL, headers={"Authorization": f"Bearer {data[CONF_TOKEN][CONF_ACCESS_TOKEN]}"}) as resp:
                resp.raise_for_status()
                info = await resp.json()
        except Exception:  # noqa: BLE001
            self.logger.exception("Could not read the Google account")
            return self.async_abort(reason="cannot_connect")
        email = str(info.get("email") or info.get("sub") or "")
        if not email:
            return self.async_abort(reason="cannot_connect")
        await self.async_set_unique_id(str(info.get("sub") or email))
        if self.source == SOURCE_REAUTH:
            self._abort_if_unique_id_mismatch(reason="wrong_account")
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data=data)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=email, data=data)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm")
        return await self.async_step_user()

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlow()


class OptionsFlow(OptionsFlowWithReload):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        coordinator = getattr(self.config_entry, "runtime_data", None)
        groups = coordinator.data.groups if coordinator and coordinator.data else {}
        options = [SelectOptionDict(value=k, label=v) for k, v in sorted(groups.items(), key=lambda x: x[1].casefold())]
        schema = vol.Schema({
            vol.Optional(CONF_GROUPS, default=self.config_entry.options.get(CONF_GROUPS, [])):
                SelectSelector(SelectSelectorConfig(options=options, multiple=True, mode=SelectSelectorMode.DROPDOWN)),
            vol.Optional(CONF_PHOTO_ONLY, default=self.config_entry.options.get(CONF_PHOTO_ONLY, False)): bool,
        })
        return self.async_show_form(step_id="init", data_schema=schema)
