# <Board title> – connectors, switches and jumpers

Hand-written reference for the people using the board. The generated pin tables are in `CONNECTORS-netlist.md` (`python gen/connectors.py`); copy from there and add what each pin is for.

All logic is 3.3 V unless stated.

## Power
### J? – <name>
<connector type, footprint, voltage range>

| Pin | Net | Notes |
|---|---|---|

## Audio
### J301 – I2S H1, 2×8 2.54 mm (template example)
Odd pins are GND. 33 Ω source resistors on all clock and data lines.

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 2 | MCLK (R301 0R from MCLK_BUF1; R302 0R DNP from SAI1_MCLK_A) |
| 3 | GND | 4 | LRCLK (R304 0R from SAI1_FS_A; R305 DNP from SAI4_FS_A) |
| 5 | GND | 6 | BCLK (R307 0R from SAI1_SCK_A; R308 DNP from SAI4_SCK_A) |
| 7 | GND | 8 | SD0 |
| 9 | GND | 10 | SD1 |
| 11 | GND | 12 | SD2 |
| 13 | GND | 14 | SD3 |
| 15 | GND | 16 | RSTn (open-drain, 10K pull-up) |

## Control
### J302 – SPI 2×6 boxed (template example)
Odd pins GND. 2 MISO (33 Ω), 4 SCLK, 6 MOSI, 8 CS, 10 RST, 12 MUTE.

### J303 – I2C 2×4 boxed (template example)
Odd pins GND. 2 SDA, 4 SCL (2K2 pull-ups), 6 RST, 8 MUTE.

## Debug

## Switches and jumpers
| Ref | Function | Positions |
|---|---|---|
