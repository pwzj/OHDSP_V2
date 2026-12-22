# Tile DSP board, revision A – connectors

Planned pinouts for the schematic. Reference numbers follow the sheet numbers in [Schematic-Design.md](Schematic-Design.md). All logic is 3.3 V and **not 5 V tolerant**.

## Power

| Ref | Type | Pins |
|---|---|---|
| J201 | DC input, screw terminal, 7–18 V | 1 VIN, 2 GND. Same as Streamer J101 |
| J202 | 5 V input, for the V1 PSU board | Same as Streamer J102 |
| JP201 | 5 V source | 1-2 external 5 V, 2-3 on-board buck |

## Audio

### J901–J904 – I2S 1 to 4, 2×8, 2.54 mm

The V2 pinout, the same as the Streamer. **Odd pins are GND.**

| Pin | Signal | J901 ball | J902 ball | J903 ball | J904 ball |
|---|---|---|---|---|---|
| 2 | MCLK | clock buffer | clock buffer | clock buffer | clock buffer |
| 4 | LRCLK | B9 | D10 | A12 | D13 |
| 6 | BCLK | A10 | B11 | B12 | D11 |
| 8 | SD0 | A8 | D9 | B13 | E13 |
| 10 | SD1 | C10 | C8 | A13 | D14 |
| 12 | SD2 | B8 | E10 | C13 | C14 |
| 14 | SD3 | C9 | D8 | A14 | E14 |
| 16 | /RST | `CONV_RSTN` | `CONV_RSTN` | `CONV_RSTN` | `CONV_RSTN` |

A V1 2×5 cable does not fit this pinout: V1 has GND on pin 10, V2 has SD1.

### S/PDIF

| Ref | Function |
|---|---|
| J1001 | Coaxial in, RCA |
| J1002 | Coaxial out, RCA |
| U1002 / U1003 | Optical in / optical out |

## Control

### J1101 – SPI host in, 2×6 boxed

This board is the slave. Odd pins are GND.

| Pin | Signal | Direction | Ball |
|---|---|---|---|
| 2 | MISO | out | C7 |
| 4 | SCLK | in | C6 |
| 6 | MOSI | in | A7 |
| 8 | CS | in | D6 |
| 10 | RST | in | test point only |
| 12 | MUTE | in | test point only |

### J1102 – I2C, 2×4 boxed

Odd pins are GND. 2 SDA, 4 SCL (2.2 kΩ pull-ups), 6 /RST, 8 MUTE (high = muted).

### J1103 – display, 2×5

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 2 | +3V3 |
| 3 | GND | 4 | DISP_SCK |
| 5 | GND | 6 | DISP_MOSI |
| 7 | DISP_MISO | 8 | DISP_CS |
| 9 | CONV_RSTN | 10 | DISP_DC |

### J1104 – analogue inputs, 1×8

1 +3V3 (through 100 Ω), 2–7 AUX1–AUX6, 8 GND. 0–3.3 V.

### J1105 – encoder and infrared, 1×6

1 +3V3, 2 ENC_A, 3 ENC_B, 4 ENC_SW, 5 IR_IN, 6 GND.

### J1106 – expansion, 2×6

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | EXP0 (A17) | 2 | EXP1 (A16) |
| 3 | EXP2 (B17) | 4 | EXP3 (B16) |
| 5 | GND | 6 | GND |
| 7 | EXP4 (B18) | 8 | EXP5 (A15) |
| 9 | EXP6 (C17) | 10 | EXP7 (B15) |
| 11 | +3V3 | 12 | +3V3 |

## USB and debug

| Ref | Function | Pins |
|---|---|---|
| J701 | USB-C, device only | does not power the board |
| J702 | STM32 SWD, 10-pin 1.27 mm | as Streamer J501, without the JTAG signals |
| J703 | STM32 debug UART, 1×3 | 1 GND, 2 TX, 3 RX. As Streamer J502 |
| J401 | FPGA JTAG, 1×6 | 1 +3V3, 2 TCK, 3 TDI, 4 TDO, 5 TMS, 6 GND |
| SW701 / SW702 | STM32 reset / boot | |

J1103 to J1106 and J401 are new pinouts for this board and can still change.
