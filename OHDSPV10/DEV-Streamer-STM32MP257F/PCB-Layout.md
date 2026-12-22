# Streamer PCB layout notes

Status 2026-12-22: outline, layer count and first placement of all 552 parts. **Only the DDR4 is routed.**

## Board

- **150 × 100 mm**, 6 copper layers (signal, GND, signal, power, GND, signal). M3 holes 5 mm in from each corner, as V1.
- 100 × 100 mm does not work: courtyards come to about 7,000 mm² including the M.2 card (70 % of the board), and the internal headers alone need about 300 mm of edge.
- Rules in the project are 0.1 mm track/clearance and 0.45/0.2 mm vias, chosen for the 0.8 mm BGA.

## Stackup and impedance

Set by `tools/kicad-pcb/stackup.py`. ENIG finish.

| Layer | Use | Below it (PCBWay 6-layer, 2116, 1 oz) |
|---|---|---|
| F.Cu | parts, DDR data, Ethernet, USB, PCIe | 0.1195 mm prepreg, Er 4.45 |
| In1 | solid GND, no splits | 0.43 mm core, Er 4.6 |
| In2 | ribbon-header signals near the board edges, power areas in the middle | 0.175 mm prepreg, Er 4.74 |
| In3 | power areas; **no copper under header traces on In2** | 0.43 mm core |
| In4 | GND, with a VDD_DDR area under the DDR address/command traces (AN5724 7.5.2, and as EV1) | 0.1195 mm prepreg |
| B.Cu | DDR address/command, decoupling, other signals | |

Widths were picked to suit both PCBWay 2116 and JLCPCB JLC06161H-3313, so either can build it. 2D field solver results (it agrees with textbook cases to 1.5 %, and gives ST's 55 ohm for EV1's 0.09 mm DDR tracks). The board house should confirm them.

| Net class | Track / gap (mm) | PCBWay | JLCPCB | Target |
|---|---|---|---|---|
| DDR_55R | 0.135 | 56 | 53 | 55 (AN5724) |
| DDR_100R_DIFF | 0.10 / 0.15 | 102 | 100 | 100 (AN5724) |
| SE_50R (RGMII, SD, eMMC) | 0.15 | 54 | 50 | 50 |
| USB_90R_DIFF, PCIE_90R_DIFF | 0.14 / 0.15 | 91 | 88 | 90 (AN5489) |
| MDI_100R_DIFF | 0.12 / 0.20 | 102 | 99 | 100 |
| HEADER_RIBBON on In2, In3 clear | 0.10 | 80 | 90 | 89 |

- An 89 ohm trace on the outer layers would be 0.03 mm wide, so header signals go on In2, between In1 and In4. With copper on In3 below them they drop to 55-60 ohm.
- Keep header traces 0.8 mm apart or more (coupling about 5-6 %; 17-18 % at 0.4 mm), wider for clocks.
- Ribbon cable, ground-signal-ground at 1.27 mm pitch, by hand calculation: about 91 ohm for 26 AWG and 106 ohm for 28 AWG, with an assumed effective Er of 2. The V1 drawing specifies 26 AWG for 89 ohm.
- 4 layers was rejected: AN5724 allows it for this package, but then all power rails share one layer, which breaks the reference plane for bottom-layer signals.

## DDR4 routing

Copied from ST's MB1936 and spread out for our thicker dielectric (`tools/kicad-pcb/ddr`). Data on F.Cu over In1 GND, address/command/clock on B.Cu over the In4 VDD_DDR area, terminators on the top side north of U201.

| Group | Length mm (ST) | Largest change in matching from ST | AN5724 limit |
|---|---|---|---|
| Byte 0 to DQS0 | 21.1 (20.4) | 0.41 mm | ±1.42 mm |
| Byte 1 to DQS1 | 37.8 (36.7) | 0.43 mm | ±1.42 mm |
| Address/command to CLK | 24.3 (23.3) | 0.56 mm | ±3.55 mm |
| DQS to CLK, byte 0 / byte 1 | -3.2 / 13.5 (-2.9 / 13.4) | 0.3 mm | ±12.06 mm |

- ST's limits include the track lengths inside the MPU package, which are only in ST's "Examples of DDR memory routing" zip. Matching here is therefore checked against ST's own routed board, not against absolute limits. **Check with ST's spreadsheet before ordering.**
- Median gap between tracks is 0.24 mm (2 x the dielectric height). About a quarter of the length is closer, mostly under the chips. ST asks for 3 x where possible.
- 0.135 mm tracks, 0.10 mm where they pass between balls. Vias 0.5/0.2 mm, which meets PCBWay's 0.15 mm ring.
- 8 pads of U1 are reduced from 0.32 to 0.275 mm so two tracks fit between them at 0.1 mm spacing.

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
