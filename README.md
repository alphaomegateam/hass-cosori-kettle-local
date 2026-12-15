# Cosori Kettle Local for Home Assistant

Local Bluetooth control of the **Cosori CS108-NK** smart gooseneck kettle, with no cloud and no VeSync app.
Built on [python-cosori-kettle](https://github.com/andrewmitchell-automations/python-cosori-kettle).

"Local" tells it apart from Cosori's cloud integration (VeSync): this one talks to the kettle directly.

> Not affiliated with Cosori, Arovast or VeSync. The protocol was decoded from Bluetooth captures of the official app.

## What you get

| Entity | Type | Notes |
|---|---|---|
| Green Tea (180 °F), Oolong (195 °F), Coffee (205 °F), Boil (212 °F) | Buttons | Start a preset |
| MyBrew temperature | Number | 104-212 °F. Setting it does not start heating |
| MyBrew start, Stop | Buttons | |
| Hold temperature | Switch | Hold for the brew that is running now |
| Hold time | Number | 1-60 min. Used by the Hold switch and as the kettle's default hold time |
| Always hold temperature | Switch (config) | Hold automatically when a preset is started on the base |
| Maintain hold off base | Switch (config) | Keep holding if the kettle is back on the base within 60 s |
| Ready alert | Switch (config) | Beep when the target temperature is reached |
| Water temperature, Target temperature, State, Mode | Sensors | Pushed by the kettle about once a second while it changes |
| Heating, On base | Binary sensors | |
| Default hold time | Sensor (diagnostic) | As reported by the kettle |

The three config switches are *assumed state*. The kettle does not report them, so Home Assistant shows the last value
it wrote.

## Requirements

- Home Assistant 2025.6 or later with Bluetooth: a local adapter or an
  [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy.html) in range of the kettle.
- The kettle allows one connection at a time. Home Assistant keeps that connection, so the VeSync app cannot connect
  at the same time.

## Install

1. In HACS, add this repository as a custom repository (category *Integration*) and install **Cosori Kettle Local**.
2. Restart Home Assistant.
3. The kettle is discovered automatically. You can also add it with **Settings → Devices & services → Add
   integration → Cosori Kettle Local**.

## Pairing

During setup, put the kettle in pairing mode and select **Submit**. (The kettle is in pairing mode for a short time
after its base gets power, so unplugging the base and plugging it in again works.)

Home Assistant then binds its own random key. **This replaces the VeSync app's pairing.** If you pair the kettle in the
app again, Home Assistant asks you to pair again.

## Example: hot water at 06:30 on weekdays

```yaml
automation:
  - alias: Kettle for morning tea
    triggers:
      - trigger: time
        at: "06:30:00"
    conditions:
      - condition: time
        weekday: [mon, tue, wed, thu, fri]
      - condition: state
        entity_id: binary_sensor.cosori_kettle_on_base
        state: "on"
    actions:
      - action: number.set_value
        target:
          entity_id: number.cosori_kettle_mybrew_temperature
        data:
          value: 175
      - action: button.press
        target:
          entity_id: button.cosori_kettle_mybrew_start
      - action: switch.turn_on
        target:
          entity_id: switch.cosori_kettle_hold_temperature
```

The kettle does not heat when it is off the base. It also does not continue a brew after you lift it and put it back,
unless *Maintain hold off base* is on and you put it back within 60 s.

## Thanks

The kettle protocol was first reverse engineered by [@barrymichels](https://github.com/barrymichels)
([CosoriKettleBLE](https://github.com/barrymichels/CosoriKettleBLE)) and extended in
[ha-cosori-kettle](https://github.com/rygwdn/ha-cosori-kettle) by Ryan Wooden ([@rygwdn](https://github.com/rygwdn)).
This integration was decoded again from fresh captures and fixes that project's open pairing issues (login before
bind, and kettles that passive proxies report without a name). The brand images come from
[@frenck](https://github.com/frenck)'s brand assets PR there, which takes them from Home Assistant's brands repository.

This integration is modelled on the [Ember Mug integration](https://github.com/sopelj/hass_ember_mug) and its library,
[python-ember-mug](https://github.com/sopelj/python-ember-mug), by Jesse Sopel ([@sopelj](https://github.com/sopelj)).
Their structure (a separate Bluetooth library, a coordinator that keeps the connection, and entity descriptions) was
the starting point here. Thank you!
