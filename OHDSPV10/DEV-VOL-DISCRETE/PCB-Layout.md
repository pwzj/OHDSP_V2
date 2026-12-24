# Discrete volume control revision A – first PCB layout

Made 2026-12-24. **A first layout to review, not ready to order.** Board file: `KiCad-Project/VOL-DISCRETE.kicad_pcb`. Pictures: [top](PCB-Top.png), [bottom](PCB-Bottom.png).

## Result

| Item | Value |
|---|---|
| Size | 140 × 100 mm, 3.2 mm holes 3.6 mm from the edges |
| Layers | 4: signals, ground, power, signals |
| Parts | 347, all on the top |
| KiCad check | 0 errors, 0 unconnected, 0 differences from the schematic. 17 warnings: 9 silkscreen, 8 narrow ground joins between neighbouring vias |
| Vias | about 1100, 0.6 mm with 0.3 mm holes |
| Smallest track and gap | 0.15 mm and 0.15 mm |

## Placement

- **Audio, top half:** one row per channel, left to right: J501, film capacitors, buffer, three fine switches, op-amp, three coarse switches, op-amp, relay, J502.
- **Each row is mirrored:** + leg above the chips, - leg below. The switch sections were assigned in the schematic to allow this.
- **Latches** between the two rows, with their outputs towards their own row.
- **Power** lower left, **monitor (U701) and controller (U601)** lower middle and right.

## Layers

- **In1:** ground everywhere, no tracks.
- **In2:** +5VA under all the audio, +3V3 under the control section, +9VA under its input filter. No +3V3 under the audio.
- **Top and bottom:** signals with ground fill. -5VA runs as tracks.

## Audio tracks

Length in mm / vias, from `pcb/audio.py`:

| Leg | Buffer to fine | Fine summing node | Fine to coarse | Coarse summing node | To the output resistor |
|---|---|---|---|---|---|
| 1+ | 30 / 0 | 36 / 2 | 29 / 0 | 33 / 2 | 16 / 2 |
| 1- | 38 / 4 | 37 / 0 | 32 / 0 | 31 / 0 | 20 / 2 |
| 2+ | 33 / 7 | 42 / 3 | 31 / 0 | 33 / 0 | 16 / 2 |
| 2- | 31 / 0 | 37 / 7 | 33 / 6 | 39 / 4 | 23 / 2 |

Clock, data and latch tracks run within 0.6 mm of one summing node, `VGC2N`, for 3 mm in total. Some also cross channel 2's summing nodes on the bottom, with the ground and +5VA layers in between. These lines only move during a volume change.

## Still to do before ordering

1. **Tidy channel 2 by hand.** It has more vias than channel 1, because the clock and latch lines cross its row. Leading them round the end of the row would clear it.
2. **Switch lines beside summing nodes:** A and B lines run within 0.6 mm of a summing node for up to 6 mm. They only move during a volume change, but that is when a click could couple in. Move them apart where there is room.
3. **+9 V input:** tracks narrow to about 0.28 mm in places. Widen by hand.
4. **U203 heat:** as on the PGA4311 board, 0.5 W at ±9 V and 0.9 W at ±12 V. Measure it on the first board.
5. **Screw terminals:** the footprint is symmetric. Fit them with the wire openings facing the board edge.
6. Check the film capacitor and relay footprints against real parts, and the header positions against the DAC board and case.
7. Move the silkscreen texts that overlap (J201, J202, D201, D501).
8. Close the open items in `Design-Notes.md` first: input protection may add parts.

## Scripts

In `pcb/`, run with KiCad's Python. Adapted from the PGA4311 board.

| File | Purpose |
|---|---|
| `floorplan.py` | positions of the main parts, reserved areas, labels |
| `place.py` | **rewrites a whole board** from the netlist |
| `route.py`, `router/router.cpp` | routes a placed board, adds the copper areas |
| `trial.sh` | routes with four settings at once and checks each, about 3 minutes |
| `drc.sh`, `rules.py`, `report.py`, `audio.py` | rule check, factory limits, supply track widths, audio tracks |

**Do not write to the project's board file with these once it has been edited by hand.** After schematic changes, use KiCad's *Update PCB from Schematic*. Routing differs slightly on every run.
