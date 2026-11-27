"""Application credentials for Google Contacts (each user brings their own OAuth client)."""

from homeassistant.components.application_credentials import AuthorizationServer
from homeassistant.core import HomeAssistant

from .const import OAUTH2_AUTHORIZE, OAUTH2_TOKEN


async def async_get_authorization_server(hass: HomeAssistant) -> AuthorizationServer:
    return AuthorizationServer(authorize_url=OAUTH2_AUTHORIZE, token_url=OAUTH2_TOKEN)


async def async_get_description_placeholders(hass: HomeAssistant) -> dict[str, str]:
    return {
        "oauth_consent_url": "https://console.cloud.google.com/auth/overview",
        "more_info_url": "https://github.com/Schimmelreiter/ha-google-contacts#setup",
        "oauth_creds_url": "https://console.cloud.google.com/auth/clients",
    }
