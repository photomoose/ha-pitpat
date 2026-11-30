# PitPat dashboard

Replace `nyla` in the entity IDs with your dog's name.

## Dashboard

Create a new dashboard, open its raw configuration editor and paste:

```yaml
views:
  - title: Nyla
    path: nyla
    type: sections
    icon: mdi:dog
    sections:
      - type: grid
        cards:
          - type: heading
            heading: Control
            heading_style: title
          - color: green
            entity: sensor.nyla_tracking_status
            grid_options:
              columns: 6
            icon: mdi:play-circle
            icon_tap_action:
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.nyla_start_a_walk
            name: Start Walk
            tap_action:
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.nyla_start_a_walk
            type: tile
            vertical: false
            visibility:
              - condition: not
                conditions:
                  - condition: state
                    entity_id: sensor.nyla_tracking_mode
                    state:
                      - walk
          - type: tile
            grid_options:
              columns: 6
            visibility:
              - condition: state
                entity_id: sensor.nyla_tracking_mode
                state:
                  - walk
            entity: sensor.nyla_tracking_status
            name: Stop Walk
            icon: mdi:stop-circle
            color: red
            vertical: false
            tap_action:
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.nyla_stop_live_tracking
            icon_tap_action:
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.nyla_stop_live_tracking
            features_position: bottom
          - color: green
            entity: sensor.nyla_tracking_status
            grid_options:
              columns: 6
            icon: mdi:play-circle
            icon_tap_action:
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.nyla_start_live_tracking
            name: Start Tracking
            tap_action:
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.nyla_start_live_tracking
            type: tile
            vertical: false
            visibility:
              - condition: not
                conditions:
                  - condition: state
                    entity_id: sensor.nyla_tracking_mode
                    state:
                      - live_tracking
          - type: tile
            grid_options:
              columns: 6
            visibility:
              - condition: state
                entity_id: sensor.nyla_tracking_mode
                state:
                  - live_tracking
            entity: sensor.nyla_tracking_status
            name: Stop Tracking
            icon: mdi:stop-circle
            color: red
            vertical: false
            tap_action:
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.nyla_stop_live_tracking
            icon_tap_action:
              action: perform-action
              perform_action: button.press
              target:
                entity_id: button.nyla_stop_live_tracking
            features_position: bottom
          - type: heading
            heading_style: title
          - type: heading
            heading: Today's Activity
            heading_style: title
          - type: entity
            entity: sensor.nyla_exercise_today
            name: Exercise
          - type: entity
            entity: sensor.nyla_distance_today
            name: Distance
          - type: entity
            entity: sensor.nyla_steps_today
            name: Steps
          - type: entity
            entity: sensor.nyla_calories_today
            name: Calories
          - type: heading
            heading_style: title
          - type: heading
            heading: Network
            heading_style: title
          - type: tile
            entity: sensor.nyla_last_sync
            name: Last Update
            vertical: false
            features_position: bottom
          - type: tile
            entity: sensor.nyla_next_expected_contact
            name: Next Update
            vertical: false
            features_position: bottom
          - type: tile
            entity: button.nyla_request_update
            name: Request Update
            hide_state: true
            vertical: false
            tap_action:
              action: toggle
            features_position: bottom
      - type: grid
        cards:
          - type: heading
            heading_style: title
            heading: Location
          - type: map
            grid_options:
              rows: 8
            show_all: false
            entities:
              - entity: device_tracker.nyla
            hours_to_show: 2
            default_zoom: 18
            auto_fit: true
            show_zone_radius: false
            theme_mode: auto
            scale_ruler: false
          - type: tile
            grid_options:
              columns: 12
            entity: sensor.nyla_geocoded_location
            name: Address
            icon: mdi:map-marker
            vertical: false
            features_position: bottom
          - type: tile
            entity: sensor.nyla_location_accuracy
            name: Accuracy
            vertical: false
            features_position: bottom
          - type: tile
            entity: sensor.nyla_last_location_fix
            name: Last Fix
            vertical: false
            features_position: bottom
        column_span: 2
    dense_section_placement: true
    badges:
      - type: entity
        entity: sensor.nyla_network
      - type: entity
        show_name: false
        show_state: true
        show_icon: true
        entity: sensor.nyla_battery
      - type: entity
        show_name: false
        show_state: true
        show_icon: true
        entity: binary_sensor.nyla_charging
        visibility:
          - condition: state
            entity_id: binary_sensor.nyla_charging
            state:
              - 'on'
      - type: alert
        show_name: true
        show_state: false
        show_icon: true
        entity: binary_sensor.nyla_needs_charging
        visibility:
          - condition: state
            entity_id: binary_sensor.nyla_needs_charging
            state:
              - 'on'
        pulse: true
        name: Low Battery
        icon: mdi:battery-alert-variant-outline
      - type: alert
        show_name: true
        show_state: false
        show_icon: true
        entity: binary_sensor.nyla_lost_contact
        pulse: true
        name: Lost Contact
        visibility:
          - condition: not
            conditions:
              - condition: state
                entity_id: binary_sensor.nyla_lost_contact
                state:
                  - 'off'
      - type: alert
        show_name: true
        show_state: false
        show_icon: true
        entity: binary_sensor.nyla_exercise_goal_met_today
        alert_color: green
        name: Goal Met
        visibility:
          - condition: state
            entity_id: binary_sensor.nyla_exercise_goal_met_today
            state:
              - 'on'
    top_margin: false
    max_columns: 3
```

## Template sensor

Used by the network badge at the top of the view. Add to `configuration.yaml`, then restart or reload template entities:

```yaml
template:
  - sensor:
      - name: "Nyla Network"
        unique_id: nyla_network
        state: "{{ states('sensor.nyla_network_operator') }} · {{ states('sensor.nyla_network_type') }}"
        icon: >
          {% set q = states('sensor.nyla_network_quality') %}
          {% set icons = {
            'pending': 'mdi:signal-off',
            'minimal': 'mdi:signal-cellular-outline',
            'poor': 'mdi:signal-cellular-1',
            'fair': 'mdi:signal-cellular-2',
            'good': 'mdi:signal-cellular-3',
            'great': 'mdi:signal-cellular-3',
          } %}
          {{ icons.get(q, 'mdi:signal-off') }}
```
