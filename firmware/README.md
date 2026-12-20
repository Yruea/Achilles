# Achilles firmware

ESP32-S3 firmware for the rev B control board. It reads CRSF from the
RadioMaster RP2, mixes arcade drive into the DRV8262, sends the weapon ESC a
servo signal, and reports battery voltage back to the radio.

```
lib/achilles_core/   crsf.{h,cpp}     CRSF parser, channel scaling, telemetry frames
                     control.{h,cpp}  failsafe, arming, mixing, voltage cap, LED
src/main.cpp         ESP32-S3 glue: UART, LEDC PWM, ADC, watchdog
test/host/           host unit tests (no hardware needed)
```

All decisions live in the core, so they run under the host tests exactly as
they do on the robot:

```bash
make -C firmware/test/host test     # 1240 checks, ASan + UBSan
make -C firmware/test/host syntax   # type-check src/main.cpp against a stub Arduino API
```

Build and flash with arduino-cli and the Espressif core (setup steps at the
top of the script):

```bash
firmware/build_esp32.sh
```

```bash
firmware/build_esp32.sh -u -p /dev/ttyUSB0
```

The first command builds into `firmware/build/`; the second builds and flashes.
`platformio.ini` is kept for PlatformIO users (`pio run -t upload`). It was not
built here: the PlatformIO registry was unreachable from the build environment.

| Core | Compiler | Flash | RAM | Warnings (`-Wall -Wextra`) |
| --- | --- | --- | --- | --- |
| arduino-esp32 3.3.13 | Espressif GCC 14.4 | 333,109 B (25 %) | 23,280 B (7 %) | 0 |
| arduino-esp32 2.0.17 | Espressif GCC 8.4 | 291,317 B (22 %) | 19,696 B (6 %) | 0 |

Flashing goes over J5 (3V3, GND, TXD0, RXD0, EN, IO0) with a 3.3 V USB-serial
adapter. Hold IO0 low while EN is released to enter the bootloader.

## Behaviour

| Item | Value |
| --- | --- |
| Control loop | 100 Hz, task watchdog resets a hung loop |
| Link loss | after 100 ms with no RC frame: drive off (nSLEEP low), weapon signal stops |
| Re-arm after link loss | arm switch must go OFF then ON again |
| Weapon arming | needs link, the AUX1 arm switch, the physical arm toggle, and the weapon stick below 5 % |
| Physical arm toggle | also ANDs the weapon signal in hardware (74LVC1G08), so firmware alone cannot spin the weapon |
| Drive | arcade mix, 30 % expo, 70 % steering rate, AUX2 = inverted driving |
| Motor voltage cap | duty limited to 12.6 V / V_bat (the gearmotors are 12 V parts on a 4S pack) |
| Low battery | below 3.5 V/cell (filtered, 0.2 V hysteresis): LED double blink |
| Telemetry | CRSF battery frame every 500 ms: voltage, total drive current from IPROPI |

Channels (0-based): 0 steer, 1 throttle, 2 weapon, 4 arm, 5 invert. Change
them in `ctl::Config`.

Status LED: slow blink = disarmed, solid = armed, fast blink = no link,
double blink = low battery, triple blink = DRV8262 fault.

## Verify on the bench before the first fight

The host tests cover the logic, not the silicon. With the robot on a stand:

`bridge()` in `src/main.cpp` follows the DRV8262 truth table for the PWM
interface (TI SLVSFV5C Table 6-4): 1/0 forward, 0/1 reverse, 1/1 brake
(high-side slow decay), 0/0 coast.

1. Switch the transmitter off with the wheels spinning: they must stop in
   under 0.2 s.
2. Set the ESC's throttle range to 1000–2000 µs. Confirm the weapon stays
   still with the physical toggle off, whatever the radio sends.
3. Compare the voltage on the radio with a meter at the XT30 (within
   0.2 V). If it is off, adjust `VBAT_RATIO`.

Both cores above compile the same source: `main.cpp` selects the LEDC and
watchdog APIs with `ESP_ARDUINO_VERSION_MAJOR`. The board's pin map is
checked against this file by `python3 pcb/check_pins.py`.
