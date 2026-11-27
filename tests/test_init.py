"""Config flow, contacts sensor, birthday calendar, options, reauth."""

import time
from datetime import date

import pytest
from homeassistant import config_entries
from homeassistant.components.application_credentials import ClientCredential, async_import_client_credential
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_entry_oauth2_flow
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.google_contacts.const import DOMAIN, OAUTH2_TOKEN, PEOPLE_API, USERINFO_URL
from custom_components.google_contacts.contact import next_birthday, to_contact

CLIENT_ID, CLIENT_SECRET = "client-id", "client-secret"

PEOPLE = {
    "connections": [
        {"resourceName": "people/c1", "names": [{"displayName": "Alex Example", "givenName": "Alex", "familyName": "Example", "metadata": {"primary": True}}],
         "photos": [{"url": "https://lh3.googleusercontent.com/a=s100", "metadata": {"primary": True}}],
         "emailAddresses": [{"value": "alex@example.org", "type": "home", "formattedType": "Home"}],
         "phoneNumbers": [{"value": "0123 456", "canonicalForm": "+49123456", "type": "mobile"}],
         "birthdays": [{"date": {"year": 1990, "month": 2, "day": 29}}],
         "memberships": [{"contactGroupMembership": {"contactGroupResourceName": "contactGroups/friends1"}}]},
        {"resourceName": "people/c2", "names": [{"displayName": "Sam Sample"}],
         "photos": [{"url": "https://lh3.googleusercontent.com/default", "default": True}],
         "birthdays": [{"date": {"month": 12, "day": 24}}]},
        {"resourceName": "people/c3"},
    ],
}
GROUPS = {"contactGroups": [
    {"resourceName": "contactGroups/friends1", "groupType": "USER_CONTACT_GROUP", "formattedName": "Friends"},
    {"resourceName": "contactGroups/myContacts", "groupType": "SYSTEM_CONTACT_GROUP", "formattedName": "My Contacts"},
]}


@pytest.fixture
async def creds(hass: HomeAssistant):
    assert await async_setup_component(hass, "application_credentials", {})
    await async_import_client_credential(hass, DOMAIN, ClientCredential(CLIENT_ID, CLIENT_SECRET), DOMAIN)


def _entry(**options):
    return MockConfigEntry(domain=DOMAIN, unique_id="sub-1", title="alex@example.org", options=options, data={
        "auth_implementation": DOMAIN,
        "token": {"access_token": "at", "refresh_token": "rt", "expires_at": time.time() + 3600, "token_type": "Bearer",
                  "scope": "x"}})


def _mock_api(aioclient_mock):
    aioclient_mock.get(f"{PEOPLE_API}/contactGroups", json=GROUPS)
    aioclient_mock.get(f"{PEOPLE_API}/people/me/connections", json=PEOPLE)


@pytest.mark.usefixtures("current_request_with_host")
async def test_config_flow(hass: HomeAssistant, hass_client_no_auth, aioclient_mock, creds) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    state = config_entry_oauth2_flow._encode_jwt(hass, {"flow_id": result["flow_id"], "redirect_uri": "https://example.com/auth/external/callback"})
    assert result["type"] == "external"
    assert "contacts.readonly" in result["url"] and "access_type=offline" in result["url"] and "prompt=consent" in result["url"]
    client = await hass_client_no_auth()
    resp = await client.get(f"/auth/external/callback?code=abcd&state={state}")
    assert resp.status == 200
    aioclient_mock.post(OAUTH2_TOKEN, json={"refresh_token": "rt", "access_token": "at", "type": "Bearer", "expires_in": 3600,
                                            "scope": "https://www.googleapis.com/auth/contacts.readonly openid"})
    aioclient_mock.get(USERINFO_URL, json={"sub": "sub-1", "email": "alex@example.org"})
    _mock_api(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(result["flow_id"])
    assert result["type"] == "create_entry" and result["title"] == "alex@example.org"
    assert result["result"].unique_id == "sub-1"


async def test_sensor_calendar_options(hass: HomeAssistant, aioclient_mock, creds, hass_client) -> None:
    _mock_api(aioclient_mock)
    entry = _entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sensor = [s for s in hass.states.async_all("sensor")][0]
    assert sensor.state == "2"
    c = sensor.attributes["contacts"]
    assert [x["name"] for x in c] == ["Alex Example", "Sam Sample"]
    assert c[0]["image"] == "https://lh3.googleusercontent.com/a=s400" and c[1]["image"] == ""
    assert c[0]["groups"] == ["Friends"] and c[0]["phones"][0]["value"] == "+49123456"
    assert c[0]["url"] == "https://contacts.google.com/person/c1" and c[0]["v"] == 1
    assert sensor.attributes["groups"] == ["Friends"]

    cal = hass.states.async_all("calendar")[0]
    client = await hass_client()
    r = await client.get(f"/api/calendars/{cal.entity_id}?start=2027-02-01T00:00:00Z&end=2027-03-02T00:00:00Z")
    events = await r.json()
    assert [e["summary"] for e in events] == ["Alex Example (37)"]
    assert events[0]["start"] == {"date": "2027-02-28"}

    # options: only the label → one contact
    res = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(res["flow_id"], {"groups": ["contactGroups/friends1"], "photo_only": False})
    await hass.async_block_till_done()
    sensor = [s for s in hass.states.async_all("sensor")][0]
    assert sensor.state == "1"


async def test_auth_error_starts_reauth(hass: HomeAssistant, aioclient_mock, creds) -> None:
    aioclient_mock.get(f"{PEOPLE_API}/contactGroups", status=401)
    entry = _entry()
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is config_entries.ConfigEntryState.SETUP_ERROR
    assert any(f["context"]["source"] == "reauth" for f in hass.config_entries.flow.async_progress())


def test_contact_and_birthday_helpers() -> None:
    assert to_contact({"resourceName": "people/c9"}, {}) is None
    c = to_contact({"resourceName": "people/c9", "emailAddresses": [{"value": "x@example.org"}]}, {})
    assert c["name"] == "x@example.org"
    assert next_birthday((None, 2, 29), date(2027, 1, 1)) == date(2027, 2, 28)
    assert next_birthday((None, 2, 29), date(2028, 1, 1)) == date(2028, 2, 29)
    assert next_birthday((None, 1, 1), date(2027, 6, 1)) == date(2028, 1, 1)


@pytest.mark.usefixtures("current_request_with_host")
async def test_config_flow_without_contacts_permission(hass: HomeAssistant, hass_client_no_auth, aioclient_mock, creds) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    state = config_entry_oauth2_flow._encode_jwt(hass, {"flow_id": result["flow_id"], "redirect_uri": "https://example.com/auth/external/callback"})
    client = await hass_client_no_auth()
    await client.get(f"/auth/external/callback?code=abcd&state={state}")
    aioclient_mock.post(OAUTH2_TOKEN, json={"refresh_token": "rt", "access_token": "at", "type": "Bearer", "expires_in": 3600, "scope": "openid"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"])
    assert result["type"] == "abort" and result["reason"] == "missing_contacts_scope"
