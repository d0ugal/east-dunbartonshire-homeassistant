# East Dunbartonshire

A [Home Assistant](https://www.home-assistant.io/) custom integration for East Dunbartonshire Council services.

## Features

- **Bin collections** — sensors and calendar for upcoming bin collection dates, looked up by address
- **School holidays** — calendars and sensors for school holidays and in-service days
- **Gritting** — the council's daily winter forecast and gritting action
- **Road closures** — a calendar of the council's emergency and scheduled closures
- **Air quality** — the current index at the council's four monitoring sites
- **Planning applications** — nearby planning applications shown as map pins, filtered to applications modified in the last 90 days

## Installation

### HACS (recommended)

1. Add this repository to HACS as a custom repository
2. Search for "East Dunbartonshire" and install
3. Restart Home Assistant

### Manual

Copy `custom_components/east_dunbartonshire` into your Home Assistant `custom_components` directory and restart.

## Setup

1. Go to **Settings > Devices & Services > Add Integration**
2. Search for "East Dunbartonshire"
3. Search for your address by street, house name or postcode
4. Select your property from the results and give it a name. The name is used in entity IDs, so avoid using your address

## Entities

Once configured, the integration creates:

- **Calendar** — shows upcoming bin collection events; works with the Home Assistant calendar card
- **Sensors** — one per bin type (Food caddy, Green bin, Grey bin), showing the date of the next collection with a `days_until` attribute. These and the calendar keep the last known dates if the council website is unavailable
- **Bin collection today** — binary sensor that is on all day when a bin is due, with a `bins` attribute listing which ones. It keeps working from the last known dates if the council website is unavailable
- **School holidays** — calendars for holidays and in-service days, with binary sensors for whether today is one. A holiday runs from the council's first listed day until pupils return, including weekends
- **School day today / tomorrow** — binary sensors that are on when pupils are due in school: not a weekend, holiday or in-service day. They do not know about unplanned closures, and read unknown beyond the dates the council has published
- **Next school break** — date sensor with `name`, `days_until` and `pupils_return` attributes
- **Gritting action** — the council's planned action in its own words, such as "No Action Required", with `action`, `forecast` and `reported` attributes. The council updates it by 3pm each day from October to April. It reads unknown if the latest report is out of date
- **Road closures** — a calendar with the road, dates, stretch affected and reason. The dates are read from sentences on the council's website: closures without clear dates are left out, and a missing or wrong year is worked out from the weekday. Check the council's page before relying on it
- **Air quality** — one sensor each for Bearsden, Bishopbriggs, Kirkintilloch and Milngavie, with the Daily Air Quality Index (DAQI) from 1 (best) to 10, and `band`, `measured` and `pollutants` attributes. Data from [Scottish Air Quality](https://www.scottishairquality.scot), © Crown copyright, under the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)
- **Geo location entities** — one per nearby planning application (within your configured search radius), shown as map pins; each entity includes `address`, `description`, `date_modified`, and `url` attributes

## Privacy

Your details stay in Home Assistant, apart from what each council service needs:

- **Bin collections** — the council website receives your address search during setup, then your property's reference number (UPRN) with each daily fetch
- **Planning applications** — the council's planning server receives the 1 km grid squares around your home, not its exact location. Distances are worked out in Home Assistant
- **School holidays, gritting, road closures and air quality** — nothing about you is sent

Properties added before names were introduced use the full address in their device name and entity IDs. To change this, rename the entry and the device under **Settings > Devices & Services**, and accept the offer to rename its entities. Automations and dashboards that use the old entity IDs need updating.

## Reporting a problem

Open the integration under **Settings > Devices & Services** and choose **Download diagnostics** from its menu. The integration's own section leaves out your address, property reference, location, bin dates and nearby applications. Home Assistant adds general details about your system, so check the file before posting it.

## Blueprints

Ready-made automations, set up from the Home Assistant UI without writing YAML:

- **Bin day Live Activity** — shows today's bins on your phone until midday ([import](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fd0ugal%2Feast-dunbartonshire-homeassistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feast_dunbartonshire%2Fbin_day.yaml))
- **School day routine** — runs your actions at a set time on school days only ([import](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fd0ugal%2Feast-dunbartonshire-homeassistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feast_dunbartonshire%2Fschool_day.yaml))
- **Gritting alert** — notifies you when the council plans to grit ([import](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fd0ugal%2Feast-dunbartonshire-homeassistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feast_dunbartonshire%2Fgritting_planned.yaml))

## Example automations

### Bin day Live Activity

Shows the bins due today on your phone from 6am to noon. Replace the entity ID and `notify.mobile_app_your_phone` with your own.

```yaml
automation:
  - alias: "Bin day"
    mode: queued
    trigger:
      - platform: time
        at: ["06:00:00", "12:00:00"]
      - platform: state
        entity_id: binary_sensor.your_address_bin_collection_today
      - platform: homeassistant
        event: start
    action:
      - if:
          - condition: time
            after: "06:00:00"
            before: "12:00:00"
          - condition: state
            entity_id: binary_sensor.your_address_bin_collection_today
            state: "on"
        then:
          - service: notify.mobile_app_your_phone
            data:
              title: "Bin day"
              message: "{{ state_attr('binary_sensor.your_address_bin_collection_today', 'bins') | join(', ') }}"
              data:
                tag: bin_collection
                live_update: true
        else:
          - service: notify.mobile_app_your_phone
            data:
              message: clear_notification
              data:
                tag: bin_collection
```

### Planning applications

The remaining examples use the `east_dunbartonshire_planning` source to identify planning application geo location entities. Replace `notify.mobile_app_your_phone` with your own notification service.

### Alert when a new application appears

Triggers whenever a new planning application geo location entity is created (i.e. a fresh application enters your search radius).

```yaml
automation:
  - alias: "New nearby planning application"
    trigger:
      - platform: event
        event_type: state_changed
    condition:
      - condition: template
        value_template: >
          {{ trigger.event.data.entity_id.startswith('geo_location.')
             and trigger.event.data.new_state is not none
             and trigger.event.data.new_state.attributes.get('source') == 'east_dunbartonshire_planning'
             and trigger.event.data.old_state is none }}
    action:
      - service: notify.mobile_app_your_phone
        data:
          title: "New planning application nearby"
          message: >
            {{ trigger.event.data.new_state.name }}
            {{ trigger.event.data.new_state.attributes.address }}
            {{ trigger.event.data.new_state.attributes.description }}
          data:
            url: "{{ trigger.event.data.new_state.attributes.url }}"
```

### Weekly digest

Sends a summary every Monday morning listing all current nearby applications.

```yaml
automation:
  - alias: "Weekly planning applications digest"
    trigger:
      - platform: time
        at: "09:00:00"
    condition:
      - condition: time
        weekday:
          - mon
      - condition: template
        value_template: >
          {{ states.geo_location
             | selectattr('attributes.source', 'eq', 'east_dunbartonshire_planning')
             | list | count > 0 }}
    action:
      - service: notify.mobile_app_your_phone
        data:
          title: "Nearby planning applications"
          message: >
            {% set apps = states.geo_location
               | selectattr('attributes.source', 'eq', 'east_dunbartonshire_planning')
               | sort(attribute='attributes.date_modified', reverse=True) | list %}
            {{ apps | count }} application(s) in the last 90 days:
            {% for app in apps %}
            - {{ app.name }}: {{ app.attributes.address }} ({{ app.attributes.date_modified }})
            {% endfor %}
```

### Alert for specific application types

Notifies only when the application description matches keywords you care about (e.g. extensions, new builds).

```yaml
automation:
  - alias: "Planning application keyword alert"
    trigger:
      - platform: event
        event_type: state_changed
    condition:
      - condition: template
        value_template: >
          {% set desc = trigger.event.data.new_state.attributes.get('description', '') | lower %}
          {{ trigger.event.data.entity_id.startswith('geo_location.')
             and trigger.event.data.new_state is not none
             and trigger.event.data.new_state.attributes.get('source') == 'east_dunbartonshire_planning'
             and trigger.event.data.old_state is none
             and desc is search('dwellinghouse|extension|erection|conversion') }}
    action:
      - service: notify.mobile_app_your_phone
        data:
          title: "Planning application: residential works nearby"
          message: >
            {{ trigger.event.data.new_state.name }}
            {{ trigger.event.data.new_state.attributes.address }}
            {{ trigger.event.data.new_state.attributes.description }}
          data:
            url: "{{ trigger.event.data.new_state.attributes.url }}"
```

### Persistent notification in the HA dashboard

Creates a dismissible notification in the Home Assistant UI for each new application.

```yaml
automation:
  - alias: "Planning application persistent notification"
    trigger:
      - platform: event
        event_type: state_changed
    condition:
      - condition: template
        value_template: >
          {{ trigger.event.data.entity_id.startswith('geo_location.')
             and trigger.event.data.new_state is not none
             and trigger.event.data.new_state.attributes.get('source') == 'east_dunbartonshire_planning'
             and trigger.event.data.old_state is none }}
    action:
      - service: persistent_notification.create
        data:
          title: "Planning application: {{ trigger.event.data.new_state.name }}"
          message: >
            **{{ trigger.event.data.new_state.attributes.address }}**

            {{ trigger.event.data.new_state.attributes.description }}

            [View application]({{ trigger.event.data.new_state.attributes.url }})
          notification_id: "planning_{{ trigger.event.data.new_state.name }}"
```
