# Google Contacts for Home Assistant

Your Google address book in Home Assistant – read only, with pictures and a birthday calendar.
Works great with the [Profile Gallery Card](https://github.com/Schimmelreiter/profile-gallery-card).

- **Sensor `Contacts`**: number of contacts; attribute `contacts` with all contacts (format below, not recorded in the history), attribute `groups` with your labels.
- **Calendar `Birthdays`**: one all-day event per birthday, with the age when the year is known.
- **Options**: only contacts with certain labels, only contacts with a picture.
- Updates once an hour. Read-only scope `contacts.readonly`; nothing leaves your Home Assistant ([privacy policy](https://schimmelreiter.github.io/privacy.html)).

## Installation

HACS → ⋮ → *Custom repositories* → `https://github.com/Schimmelreiter/ha-google-contacts`, type *Integration*. Install, restart Home Assistant.
Or copy `custom_components/google_contacts` into your configuration folder.

## Setup

Google needs an OAuth client of your own (free, about 10 minutes):

1. [Create a project](https://console.cloud.google.com/projectcreate) in Google Cloud.
2. [Enable the People API](https://console.cloud.google.com/apis/library/people.googleapis.com).
3. [Google Auth Platform](https://console.cloud.google.com/auth/overview) → *Get started*: app name, support e-mail, audience **External**, contact e-mail.
4. *Data access* → add the scope `.../auth/contacts.readonly`.
5. *Branding*: app home page and privacy policy link (required for publishing; any page of yours).
6. *Audience* → **Publish app** (status *In production*). In *Testing* status Google logs you out after 7 days. Google then shows a one-time “Google hasn’t verified this app” screen when you log in – choose *Advanced* → *Go to …*; that is expected for a private client.
7. *Clients* → *Create client*: type **Web application**, authorized redirect URI `https://my.home-assistant.io/redirect/oauth`. Keep client ID and secret.
8. Home Assistant → *Settings* → *Devices & services* → *Add integration* → **Google Contacts**. Enter client ID and secret when asked, log in with Google. On Google’s permission screen tick **“See and download your contacts”** – without it the integration stops with a hint.

## Contact format (version 1)

Each entry of the attribute `contacts`:

| Field | Meaning |
|---|---|
| `v` | format version (`1`) |
| `id` | Google resource ID (`c…`) |
| `name`, `given`, `family`, `nickname` | names |
| `image` | picture (400 px), empty without picture |
| `emails[]`, `phones[]` | `{ value, type }` (phones in international format) |
| `address`, `city` | primary postal address |
| `organization`, `title` | company and job title |
| `birthday` | `YYYY-MM-DD`, or `--MM-DD` without year |
| `note` | first 500 characters of the note |
| `urls[]` | web addresses |
| `groups[]` | label names |
| `url` | link to the contact in Google Contacts |

New fields may be added; existing fields keep their meaning within a version.

## Example: address book with the Profile Gallery Card

```yaml
type: custom:profile-gallery-card
title: Address book
source:
  entity: sensor.google_contacts_alex_example_org_contacts
  attribute: contacts
preset: google_contacts
mode: browse
search: true
```

More examples are in the [card’s documentation](https://github.com/Schimmelreiter/profile-gallery-card#examples).

## License

GPL-3.0
