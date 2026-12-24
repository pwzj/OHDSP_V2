# Discrete volume control – connectors and switches

Pin tables generated from the schematic are in `CONNECTORS-netlist.md`. All logic is 3.3 V.

## Power: ±9 V (±8 to ±12 V)

| Ref | Pin 1 | Pin 2 |
|---|---|---|
| J201 | +9 V | GND |
| J202 | GND | -9 V |

Power this board and the DAC together (see Design-Notes, section 6).

## Audio: J501 FROM DAC, J502 TO BUF / AMP (2×10 boxed)

Same pinout as the V1 DAC and BUF boards. Pins 12, 14, 16 and 18 (channels 3 and 4) are open on J501 and GND on J502. All other pins are GND.

| Channel | + | - |
|---|---|---|
| 1 | 4 | 6 |
| 2 | 8 | 10 |

## Control

**J801 I2C HOST, J802 I2C LINK (2×4 boxed, in parallel).** Odd pins GND, 2 SDA, 4 SCL, 6 RST (low = mute request), 8 MUTE (high = mute request). The host has the pull-ups. R801/R802 are for use without one.

**J803 KNOB (1×5).** Rotary encoder with push switch.

| 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|
| +3V3 | GND | A | B | Switch |

## Switches: SW801

| Switch | Use (set by firmware) |
|---|---|
| 1, 2 | I2C address of this board |
| 3 | Follow the link |
| 4 | Spare |

## Debug

J601 and J701: 10-pin 1.27 mm SWD for the controller (U601) and monitor (U701). J602: controller UART, 1 GND, 2 TX, 3 RX.

## LEDs

PWR, STAT and MUTE (controller), MON (monitor OK) and FAULT (monitor has tripped).

## Test points

TP201 GND, TP202 +5VA, TP203 -5VA, TP204 +5VD, TP205 +3V3.
