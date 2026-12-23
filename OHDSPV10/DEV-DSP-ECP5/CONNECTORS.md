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

## Control

### J1001 – SPI host in, 2×6 boxed

This board is the slave. Odd pins are GND.

| Pin | Signal | Direction | Ball |
|---|---|---|---|
| 2 | MISO | out | C7 |
| 4 | SCLK | in | C6 |
| 6 | MOSI | in | A7 |
| 8 | CS | in | D6 |
| 10 | RST | in | test point only |
| 12 | MUTE | in | test point only |

### J1002 – I2C, 2×4 boxed

Odd pins are GND. 2 SDA, 4 SCL (2.2 kΩ pull-ups), 6 /RST, 8 MUTE (high = muted).

### J1003 – expansion, 2×6

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | EXP0 (A17) | 2 | EXP1 (A16) |
| 3 | EXP2 (A18) | 4 | EXP3 (B17) |
| 5 | GND | 6 | GND |
| 7 | EXP4 (B16) | 8 | EXP5 (B18) |
| 9 | EXP6 (A15) | 10 | EXP7 (C17) |
| 11 | +3V3 | 12 | +3V3 |

S/PDIF, display, analogue inputs, encoder and infrared are left for a later board.

## USB and debug

| Ref | Function | Pins |
|---|---|---|
| J701 | USB-C, device only | does not power the board |
| J702 | STM32 SWD, 10-pin 1.27 mm | as Streamer J501, without the JTAG signals |
| J703 | STM32 debug UART, 1×3 | 1 GND, 2 TX, 3 RX. As Streamer J502 |
| J704 | FPGA serial, 1×3, for a 3.3 V USB serial adapter | 1 GND, 2 FPGA receives, 3 FPGA sends. Power the board first |
| J401 | FPGA JTAG, 1×6 | 1 +3V3, 2 TCK, 3 TDI, 4 TDO, 5 TMS, 6 GND |
| SW701 / SW702 | STM32 reset / boot | |

J1003, J704 and J401 are new pinouts for this board and can still change.
