# Handoff – Tile DSP revision A schematic

Last updated: 2026-12-23. Read [the Tile DSP handoff](../DEV-DSP-ECP5/HANDOFF.md) first for the whole project.

## Phase

Generator phase: sheets are made by `gen/sheets/*.py`. A first PCB layout exists: read [PCB-Layout.md](PCB-Layout.md).

## Sheets

| Page | Sheet | Refs | Content |
|---|---|---|---|
| 2 | Power_Input | 2xx | 7–18 V input, 5.2 V buck, external 5 V, source jumper |
| 3 | Power_Rails | 3xx | +3V3 and +1V1 bucks, +2V5 and +3.3VA LDOs, supply links, supervisor |
| 4 | FPGA_Power_Config | 4xx | FPGA supplies and decoupling, straps, flash, JTAG |
| 5 | FPGA_IO | U401 | FPGA banks 0–3, 6, 7 |
| 6 | SDRAM | 6xx | 32 MB SDRAM |
| 7 | Controller | 7xx | STM32G0B1, USB-C, SWD, debug and FPGA serial headers |
| 8 | Clocks | 8xx | two oscillators, three clock buffers |
| 9 | I2S_Headers | 9xx | four 2×8 and four V1-style 2×5 headers, reset buffer |
| 10 | Control | 10xx | SPI host, I2C, expansion, LEDs, mounting holes |

## Last check (2026-12-23)

- KiCad ERC: 0 errors, 0 warnings.
- `verify.py`: no split or merged nets on any sheet.
- `check_design.py`: all 381 FPGA balls, all 48 STM32 pins, 317 parts' footprints and pads, and the three feedback dividers pass.

These checks prove the schematic matches the design guide. They do not prove the design guide is right: nothing has been built.

## Worth knowing

- **`FPGA_RX` and `FPGA_TX`** are the FPGA's `mcu_rx` and `mcu_tx`. The STM32's own `MCU_TX` is the other end of `FPGA_RX`, so the names must not be mixed.
- **R390, R391 and R392 are marked "do not populate".** They are the three supply links, fitted by hand during the first power-up.
- `gen/neat.py` differs from the template: capacitors can be tied to one IC (`near=`), text placement is fixed, and every net that matters gets a name. The template and other boards were left alone.
- `gen/check_design.py` found three V1 symbols without a footprint, which ERC does not report. Run it after every change.
- Parts were added to `kicad-libs-v10` by `tools/kicad-gen/addstock_tiledsp.py`.
- **The FPGA code does not yet drive I2S 5–8 or `i2s_rstn`.** Until it does, every I2S converter stays in reset, held by R938. The STM32 also needs a command to request a converter reset.

## Open items

1. Part numbers still to choose: F201 (1812 resettable fuse, 2 A hold, 24 V or more) and R391 (2 mΩ 1 %, 1206).
2. TI design tool check of all three bucks.
3. FPGA core current at full load, from Lattice's calculator.
4. Compare power, straps, flash and JTAG with the ULX3S's open schematic.
5. SDRAM data sheet against the symbol. The symbol is the Micron part with the standard pinout.
6. NB3L553 data sheet not read; the circuit follows V1 and the Streamer.
7. Distributor stock and prices for every part.
8. PCB: the open items in PCB-Layout.md.

## Next steps

1. Owner reviews the schematic in KiCad.
2. Open items 1 to 4.
3. Owner reviews the PCB placement, then the hand work listed in PCB-Layout.md.
