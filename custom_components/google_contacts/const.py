"""Constants for Google Contacts."""

from datetime import timedelta

DOMAIN = "google_contacts"

OAUTH2_AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
OAUTH2_TOKEN = "https://oauth2.googleapis.com/token"
OAUTH2_SCOPES = [
    "https://www.googleapis.com/auth/contacts.readonly",
    "https://www.googleapis.com/auth/userinfo.email",
    "openid",
]

PEOPLE_API = "https://people.googleapis.com/v1"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
PERSON_FIELDS = ",".join([
    "names", "nicknames", "emailAddresses", "phoneNumbers", "photos", "addresses", "birthdays",
    "organizations", "urls", "biographies", "memberships", "events", "relations", "metadata",
])
PAGE_SIZE = 1000

CONF_GROUPS = "groups"  # contact group resource names to show; empty = all contacts
CONF_PHOTO_ONLY = "photo_only"

UPDATE_INTERVAL = timedelta(hours=1)
CONTACT_URL = "https://contacts.google.com/person/{id}"
