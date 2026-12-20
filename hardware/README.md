# Junction Guard 4.1 — tabletop hardware interface
This is a proposed wiring and firmware integration guide, not validated circuitry. Verify module datasheets, power supply capacity, IR output voltages and physical sensor orientation before powering. Do not deploy on public roads.

## Parts and proposed pin map
ESP32 WROOM-32 dev board; PCF8575 at 0x20; sensors S1–S10 active LOW; 3 MAX7219 matrices with 5 V logic via 74HCT245N; regulated 5 V and 3.3 V; suitable resistors, grounds and decoupling. Future HC-SR04 sensors are not connected or supported in this release.

| Signal | Mapping |
|---|---|
| PCF8575 SDA / SCL | ESP32 GPIO 21 / 22 |
| S1, S2 west | PCF P0, P1 |
| S3, S4 east | PCF P2, P3 |
| S5, S6 south | PCF P4, P5 |
| S7–S10 boundary | PCF P6–P9 (check port labels: P10/P11 may denote second bank bits 0/1) |
| Matrix DIN / CLK | ESP32 GPIO23 / GPIO18 via HCT buffer |
| Display A / B / C CS | ESP32 GPIO25 / GPIO26 / GPIO27 via HCT buffer |

PCF8575 must be wired in the 3.3 V logic domain with compatible I2C pull-ups; address straps must match 0x20. Firmware releases all quasi-bidirectional ports by writing 1s before reads. Verify actual breakout labels. A sensor powered from 5 V may output 5 V: use appropriate level conversion or verified open-collector output with a 3.3 V pull-up; never apply 5 V to the ESP32 or 3.3 V PCF inputs. The HCT245 is for ESP32-to-matrix signals (five output channels), not bidirectional I2C or IR sensor voltage conversion. Set direction and OE as specified in the actual datasheet; use common ground, current-rated 5 V supply for matrices and proper decoupling. Do not assume the ESP32 USB regulator can power three matrices. Connect and check one module at a time. Hardware pin map is a proposed default only.

References: https://www.ti.com/product/PCF8575 • https://www.ti.com/product/SN74HCT245 • https://www.analog.com/en/products/max7219.html

## Firmware and protocol
Arduino IDE: select exact ESP32 board, connect USB data cable, open junction_guard/junction_guard.ino, compile and upload. No extra Arduino libraries beyond built-in Wire.
Defaults: 15 cm between each pair, placeholder 30 cm from downstream sensor to zone, placeholder 30 cm occupancy length. Measure the actual three offsets and adjust SPACING, REMAINING and OCCUPANCY. Incoming sequence A then B; reverse B then A gives outbound evidence, not an inbound track. Same-pair overlapping arrivals or timeouts latch a partial fault until board reset after inspection. Four boundary channels provide observed presence only, not complete occupancy or safe-clearance verification.
USB at 115200 baud. Board emits JSON lines:
```json
{"type":"vehicle","direction":"IN","approach":"W","speed":0.5,"distance":0.3}
{"type":"heartbeat","protocol":2,"occupied":false,"fault":false,"sensors":0,"displays":"000","directions":"IDD"}
```
sensors is a 10-bit mask, bit 0 = S1; 1 = detected. directions are W,E,S with I=inbound, O=outbound, D=no evidence. displays are W,E,S with 0 blank, 1 caution symbol, 2 warning exclamation, 3 fault X. A board reporting a display command does not prove the display is illuminating. Matrix orientation varies; verify mapping. Bridge sends CMD followed by three digits and newline, e.g. CMD 220. Board combines local estimate and server commands; it does not permit a server IDLE to override its active local hazard. Timeout or detected fault shows caution/fault unless warning is active. Firmware does not implement full sensor-fusion, all fault classes, scrolling text, or field-grade edge algorithms.
Run locally, not against Railway. Use optional --scale only after calibrating all tabletop dimensions consistently. Backend uses illustrative real-scale zone and vehicle lengths; uncalibrated runs are integration tests only.

## Bench test order
1. Verify each sensor input channel and each matrix separately.
2. Verify heartbeat and commands in simulation, including separated arrivals and fault injection.
3. Run all three input pairs in live lab mode individually, record direction and speed error.
4. Test simultaneous approaches, boundary blockage, unplugged bridge and known fault scenarios. Confirm conservative warning behaviour and inspect power/heat.
5. Record actual timings, failures and component cost. Unverified firmware and physical electronics must not be described as validated.
