# Streamer PCB layout notes

Status 2026-12-22: outline, layer count and first placement of all 552 parts. **Nothing is routed.**

## Board

- **150 × 100 mm**, 6 copper layers (signal, GND, signal, power, GND, signal). M3 holes 5 mm in from each corner, as V1.
- 100 × 100 mm does not work: courtyards come to about 7,000 mm² including the M.2 card (70 % of the board), and the internal headers alone need about 300 mm of edge.
- The dielectric stackup, impedances and net classes are **not set**. The MB1936 KiCad conversion has no stackup data, so take it from the PCB maker.
- Rules in the project are 0.1 mm track/clearance and 0.45/0.2 mm vias, chosen for the 0.8 mm BGA. Check them against the PCB maker.

## Floorplan (top view)

| Edge | Contents |
|---|---|
| Right (external) | USB-A J1001, USB-C J1002, RJ45 J801, TOSLINK U903 |
| Top | power J101 (7–18 V) and J102 (5 V), microSD J601, SPI J301–J304 |
| Left | I2C J305–J308 |
| Bottom | I2S J901–J903, SWD J501, boot switch SW501, power/reset/user buttons and LEDs. Console J502 and RTC cell J401 just behind |
| Inside | Pi header J1101, with the HAT extending over the board towards the top edge |

- U1 is turned 90° so Ethernet and USB face the connector edge, DDR4 faces up and storage faces left.
- U1 and U201 keep the exact relative position of U27/U29 on ST's EV1, so ST's DDR routing can be used as a pattern.
- PMIC, MPU, DDR4 and PHY passives start from EV1 positions. EV1 terminates the address bus behind its second DRAM; here the terminations sit either side of U201.
- Rear (105 parts): MPU and DDR decoupling, DNP options, and a few 0402s that did not fit on top.

## Open points

1. **J701** has no footprint in the schematic. The board uses the new `OHDSP-Electromech:M2_KeyE_Socket_2230`, derived from the Key M socket in KiCad's CM5 demo (CERN-OHL-S). Check it against the chosen socket's drawing, then set the field in the schematic.
2. **J901–J903** use the unboxed 2×8 footprint from the schematic. Space is held for the new `OHDSP-V1-Footprints:CONN_DIL_2X8_BOX_1MM`, which has the same pads.
3. **STPMIC25 footprint corrected:** pads 15, 16, 44 and 56 and the eight corner tabs had lost a 90° rotation when extracted from EV1, which shorted neighbouring supply pins. It now matches EV1. The tabs now carry the number of the corner pin they touch; confirm that against ST's package drawing. The other ten footprints extracted from EV1 match it. `extract_fp.py` has not been fixed.
4. A Pi HAT covers part of the MPU, so a heatsink there needs a tall stacking header.
5. microSD is on the top edge, close to its MPU pins, not on the external edge.
6. DRC still reports silkscreen warnings, 499 unrouted connections and 4 USB-C pad-to-peg hole clearances of 0.194 mm (stock footprint; rule is 0.25 mm).

## Scripts

`tools/kicad-pcb/` – see its README. `place.py` **overwrites the PCB**; do not run it after hand edits.
