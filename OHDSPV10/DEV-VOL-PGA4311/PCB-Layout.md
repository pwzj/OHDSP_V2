# Volume control revision A – first PCB layout

Made 2026-12-24. **A first layout to review, not ready to order.** Board file: `KiCad-Project/VOL-PGA4311.kicad_pcb`. Pictures: [top](PCB-Top.png), [bottom](PCB-Bottom.png).

## Result

| Item | Value |
|---|---|
| Size | 100 × 100 mm, 3.2 mm holes 3.6 mm from the edges |
| Layers | 4: signals, ground, power, signals |
| Parts | 209, all on the top |
| KiCad check | 0 errors, 0 unconnected, 0 differences from the schematic. 15 warnings: 14 silkscreen, 1 narrow ground join |
| Vias | about 570, 0.6 mm with 0.3 mm holes |
| Smallest track and gap | 0.15 mm and 0.15 mm |

## Placement

- **Audio, top half, left to right:** J501, film capacitors, volume chips, 100 Ω resistors and relays, J502.
- **Power, lower left:** screw terminals, input capacitors, then the four regulators.
- **Control, lower right:** U701 (monitor) in the middle, U601 (controller) below it, I2C on the bottom edge, knob, switches and LEDs on the right.

## Layers

- **In1:** ground everywhere, no tracks.
- **In2:** +3V3, with an area for +5VA from its regulator to the volume chips.
- **Top and bottom:** signals with ground fill. Copper areas at the U202, U203 and U204 tabs spread heat.

## Still to do before ordering

1. **Tidy the audio tracks by hand.** From volume chip to output resistor, the legs are 29–52 mm. `AO4P` is the longest, with 6 vias, against 29 mm for `AO4N`.
2. **Keep +3V3 away from audio.** In2 carries +3V3 under the relays and film capacitors, next to any audio track on the bottom. Consider ground there instead.
3. **+9 V input:** the track narrows to 0.27 mm in places. That is enough for about 0.2 A, but widen it by hand.
4. **U203 heat:** 0.5 W at ±9 V, 0.9 W at ±12 V. Check the copper area, and measure it on the first board.
5. **Screw terminals:** the footprint is symmetric. Fit them with the wire openings facing the board edge.
6. Check the film capacitor and relay footprints against real parts, and the header positions against the DAC board and case.
7. Move the silkscreen texts that overlap pads (Q501, Q502, D201, D501, D822).

## Scripts

In `pcb/`, run with KiCad's Python. Adapted from the Tile DSP board.

| File | Purpose |
|---|---|
| `floorplan.py` | positions of the main parts, keep-out areas, labels |
| `place.py` | **rewrites a whole board** from the netlist |
| `route.py`, `router/router.cpp` | routes a placed board, adds the copper areas |
| `trial.sh` | routes with four settings at once and checks each |
| `drc.sh`, `rules.py`, `report.py` | rule check, factory limits, track lengths and widths |

**Do not write to the project's board file with these once it has been edited by hand.** After schematic changes, use KiCad's *Update PCB from Schematic*. Routing differs slightly on every run.
