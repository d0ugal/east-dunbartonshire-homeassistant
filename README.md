# East Dunbartonshire

A [Home Assistant](https://www.home-assistant.io/) integration for people who live in East Dunbartonshire. It brings in the council's bin dates, school holidays, gritting reports, road closures and planning applications, and local air quality.

It is not made or endorsed by the council. It reads the council's public website, so it can stop working when the website changes.

## What you can do with it

- Get reminded which bin to put out, on the morning of the collection
- Run a morning routine only on school days
- Hear about gritting the evening before, and road closures before you set off
- Remember to renew your green bin permit before the season starts
- Find out about a planning application near you when it is lodged

[Blueprints](#blueprints) cover most of these without writing any YAML.

## Installation

You need Home Assistant 2026.10 or later.

**With [HACS](https://hacs.xyz):** open HACS, choose **Custom repositories** from the menu, and add `https://github.com/d0ugal/east-dunbartonshire-homeassistant` as an integration. Then download **East Dunbartonshire** and restart Home Assistant.

**By hand:** copy `custom_components/east_dunbartonshire` into the `custom_components` directory of your Home Assistant configuration, and restart Home Assistant.

## Setup

[Add the integration](https://my.home-assistant.io/redirect/config_flow_start/?domain=east_dunbartonshire), or go to **Settings > Devices & services > Add integration** and search for "East Dunbartonshire".

| Field | What to enter |
| --- | --- |
| Address | Part of your address, such as the street, house name or postcode |
| Property | Yours, from the search results |
| Name | What to call it. This becomes part of the entity IDs, so avoid using your address |

You can add more than one property. The council-wide entities, such as school holidays, are only created once.

**Moving house?** Open the integration's menu and choose **Reconfigure**. Your entities keep their names and history.

**Options:** choose **Configure** to set how far to look for planning applications, from 100 m to 5 km. The default is 500 m around the home location set in Home Assistant.

## Entities

### Your property

| Entity | Type | What it shows |
| --- | --- | --- |
| Food caddy, Green bin, Grey bin, Brown bin, Blue bin | Sensor | The next collection date, with a `days_until` attribute. Unknown if the council does not list that bin for your property |
| Bin collection today | Binary sensor | On all day when a bin is due, with a `bins` attribute listing which |
| Bin collections | Calendar | The next collection of each bin |
| Nearby planning applications | Sensor | How many there are, with the ten most recent in an attribute |
| New planning application | Event | Fires once for each application that appears, with its `reference`, `address`, `description`, `distance_m` and `url` |
| One for each application | Geolocation | A map pin, from the source `east_dunbartonshire_planning` |

### East Dunbartonshire Schools

| Entity | Type | What it shows |
| --- | --- | --- |
| School day today, School day tomorrow | Binary sensor | On when pupils are due in school: not a weekend, holiday or in-service day |
| School holiday today | Binary sensor | On from the first day of a break until pupils return, including weekends |
| In-service day today | Binary sensor | On when the schools are open to staff only |
| Next school break | Sensor | Its first day, with `name`, `days_until` and `pupils_return` attributes |
| School holidays, In-service days | Calendar | Every date the council has published |
| School holiday years available | Sensor | The published school years. It changes when a new one comes out |

### East Dunbartonshire Roads

| Entity | Type | What it shows |
| --- | --- | --- |
| Gritting action | Sensor | The council's plan in its own words, such as "No Action Required", with a `forecast` attribute |
| Road closures | Calendar | Emergency and scheduled closures, with the stretch affected and the reason |

### East Dunbartonshire Air Quality

| Entity | Type | What it shows |
| --- | --- | --- |
| Bearsden, Bishopbriggs, Kirkintilloch, Milngavie | Sensor | The [Daily Air Quality Index](https://www.scottishairquality.scot/air-quality/daqi) (DAQI) from 1, the best, to 10, with `band`, `measured` and `pollutants` attributes |

### East Dunbartonshire Garden Waste

| Entity | Type | What it shows |
| --- | --- | --- |
| Permits on sale | Binary sensor | On from when the council says a season's green bin permits are on sale, until that season ends in November. The `season` attribute is its year |

## Blueprints

Ready-made automations that you set up from the Home Assistant interface. The notifications need the companion app.

| Blueprint | What it does | |
| --- | --- | --- |
| Bin day Live Activity | Shows today's bins on your phone until midday | [Import](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fd0ugal%2Feast-dunbartonshire-homeassistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feast_dunbartonshire%2Fbin_day.yaml) |
| School day routine | Runs your actions at a set time, on school days only | [Import](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fd0ugal%2Feast-dunbartonshire-homeassistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feast_dunbartonshire%2Fschool_day.yaml) |
| Gritting alert | Notifies you when the council plans to grit | [Import](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fd0ugal%2Feast-dunbartonshire-homeassistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feast_dunbartonshire%2Fgritting_planned.yaml) |
| Garden waste permit | Reminds you to buy a green bin permit when they go on sale, and again two weeks before the season starts | [Import](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fd0ugal%2Feast-dunbartonshire-homeassistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feast_dunbartonshire%2Fgarden_waste_permit.yaml) |
| New planning application | Notifies you when one appears nearby, optionally only if it mentions certain words | [Import](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fd0ugal%2Feast-dunbartonshire-homeassistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feast_dunbartonshire%2Fplanning_application.yaml) |

## Example automation

Announce tomorrow's bin at 7pm. Replace the calendar and the action with your own.

```yaml
automation:
  - alias: Bins tomorrow
    triggers:
      - trigger: calendar
        entity_id: calendar.home_bin_collections
        event: start
        offset: "-05:00:00"
    actions:
      - action: notify.persistent_notification
        data:
          title: Put the bin out
          message: "{{ trigger.calendar_event.summary }} tomorrow"
```

## How often it updates

| Data | Checked |
| --- | --- |
| Bins, school holidays and garden waste permits | Daily, or hourly after a failure |
| Planning applications | Every 4 hours |
| Road closures | Every 3 hours |
| Gritting and air quality | Hourly |

Anything that depends on the date, such as "today" and `days_until`, changes at midnight without contacting the council.

If the council's website is down, the bin entities carry on with the dates they already have until those pass.

## Known limitations

- **Bins:** the council only publishes the next date for each bin, so the calendar does not look further ahead.
- **Schools:** unplanned closures, such as for snow, are not included. Everything reads unknown beyond the dates the council has published.
- **Gritting:** the council updates its report by 3pm each day from October to April. The sensor reads unknown when there is no current report. Do not rely on it for safety.
- **Garden waste permits:** the council announces the sale in a sentence that it words differently each year, so the sensor may miss it. The blueprint reminds you on 14 February whatever the sensor says. The integration does not know whether you have a permit.
- **Road closures:** the dates are read from sentences on the council's page. Closures without clear dates are left out, and a missing or wrong year is worked out from the weekday. Check the council's page before relying on one.
- **Planning:** only applications changed in the last 90 days are shown. The council's planning server is often unavailable.

## Privacy

Your details stay in Home Assistant, apart from what each service needs:

- **Bins:** the council's website receives your address search during setup, then your property's reference number (UPRN) with each check.
- **Planning applications:** the council's planning server receives the 1 km grid squares around your home, not its exact location. Distances are worked out in Home Assistant.
- **Everything else:** nothing about you is sent.

Properties added before version 0.5.0 use the full address in their device name and entity IDs. To change this, rename the entry and the device under **Settings > Devices & services**, and accept the offer to rename its entities. Automations and dashboards that use the old entity IDs need updating.

## Troubleshooting

| Problem | What to try |
| --- | --- |
| No addresses found | Search for less, such as only the street name |
| A bin is unknown | Check it is listed for your property on the [council's website](https://www.eastdunbarton.gov.uk/services/a-z-of-services/bins-waste-and-recycling/bins-and-recycling/collections/) |
| Planning entities are unavailable | The planning server is probably down. They come back by themselves |

If that does not help, [open an issue](https://github.com/d0ugal/east-dunbartonshire-homeassistant/issues) and attach the diagnostics: open the integration under **Settings > Devices & services** and choose **Download diagnostics** from its menu. The integration's own section leaves out your address, property reference, location, bin dates and nearby applications. Home Assistant adds general details about your system, so check the file before posting it.

## Removal

Open the integration under **Settings > Devices & services**, and choose **Delete** from its menu. To remove its files as well, remove it in HACS, or delete the `custom_components/east_dunbartonshire` directory, and restart Home Assistant.

## Development

The tests run in a real Home Assistant core, with the council's pages served from fixtures. You need [uv](https://docs.astral.sh/uv/), and Docker for the linter.

```sh
make test       # unit tests
make test-live  # check the council's real website
make types      # mypy, in strict mode
make lint
```

[quality_scale.yaml](custom_components/east_dunbartonshire/quality_scale.yaml) tracks the integration against Home Assistant's [Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/).

## Data sources

Council data comes from [East Dunbartonshire Council](https://www.eastdunbarton.gov.uk). Air quality data comes from [Scottish Air Quality](https://www.scottishairquality.scot), © Crown copyright, under the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
