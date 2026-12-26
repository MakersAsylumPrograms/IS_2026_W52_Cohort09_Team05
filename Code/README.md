
This folder will contain all of your Arduino & other code files.# Aeris firmware

| Sketch | What it does |
|---|---|
| `aeris_monitor` | Main program: reads the sensors and draws the landscape dashboard, every 15 s |
| `aeris_sensor_test` | Prints sensor readings to the Serial Monitor |
| `aeris_display_test` | Cycles colours on the TFT |

## Setup
Arduino IDE, board **ESP32 Dev Module**, Serial Monitor at 115200.
Libraries: Adafruit GFX Library, Adafruit ILI9341, DHT sensor library, Adafruit Unified Sensor (and Adafruit BusIO if asked).

## Pins
| Part | GPIO |
|---|---|
| TFT MOSI, CS, DC, RST, CLK | 23, 22, 21, 19, 18 |
| MQ135, MQ9, dust sensor output (each through a 10k/10k divider) | 34, 35, 32 |
| Dust sensor LED (via BC547, HIGH = on) | 27 |
| DHT22 data | 33 |

## Notes
- Gas readings are the % rise above a clean-air baseline taken after a 3 minute warm-up. Send `z` to re-zero.
- "INDEX" is a rough indicator, not an official AQI. This is not a safety alarm.
- Do not connect USB and the 12 V supply at the same time.
