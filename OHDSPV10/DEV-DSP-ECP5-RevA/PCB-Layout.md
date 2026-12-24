# Tile DSP revision A – first PCB layout

Made 2026-12-23. **A first layout to review, not ready to order.** Board file: `KiCad-Project/DSP-ECP5-RevA.kicad_pcb`. Pictures: [top](PCB-Top.png), [bottom](PCB-Bottom.png).

## Result

| Item | Value |
|---|---|
| Size | 100 × 100 mm, 3.2 mm holes 3.6 mm from the edges |
| Layers | 4: signals and local power, ground, power, signals |
| Parts | 317, of which 90 on the bottom (0402, 0603 and 0805 only) |
| KiCad check | 0 errors, 0 unconnected, 0 differences from the schematic; 55 silkscreen warnings |
| Vias | about 750, 0.5 mm with 0.2 mm holes |
| Smallest track and gap | 0.1 mm and 0.1 mm |
| +1V1 loss at 2 A | about 9.5 mV in the power layer to the FPGA's core vias (`pcb/drop.py`) |

The factory must accept 0.1 mm tracks and 0.2 mm holes on four layers. Check its price for both.

## Placement

- **Top edge:** I2S 1, 2, 3. **Right:** I2S 4, 7, 8. **Left:** I2S 5, 6, SPI host, USB-C. **Bottom:** serial, I2C, 5 V jumper, 5 V and 7–18 V inputs.
- FPGA in the middle, SDRAM on its right, clocks upper left, STM32 lower left, all three bucks lower right.
- FPGA capacitors are on the bottom, under the ground and core balls and just outside the FPGA.

## Layers

- **In1:** ground everywhere, no tracks.
- **In2:** +3V3, with areas for +1V1 (regulator to FPGA core), +5V (jumper to the bucks) and +3.3VA (clocks). No signal tracks. A track here once cut the +1V1 path, so check this layer after any change.

## Still to do before ordering

1. **`SDRAM_A1` is 72 mm long with 14 vias, and `SDRAM_BA0` 47 mm with 6.** Reroute them by hand; most others are under 30 mm. Then check memory timing.
2. **USB D+ and D−** are routed as ordinary tracks. Route them side by side.
3. **Regulators:** compare each buck with TI's layout example, and add copper for heat, mostly on the 5 V one. Check input, 5 V and 3.3 V copper for their full current.
4. **+2V5 and +3.3VA** run partly as tracks. Check their width along the whole path.
5. **SDRAM and MCLK return paths:** +3.3VA, +5V and +1V1 areas split the power layer. Bottom tracks that cross a split need ground beside them.
6. Check the header, USB-C and screw terminal positions against the case and real parts, and the 2×8 boxed header footprint.
7. Finish the silkscreen: some part numbers overlap pads.
8. Set the board stackup to the chosen factory's four-layer build.
9. Assembly: 90 parts on the bottom means two-sided assembly.

## Scripts

In `pcb/`, run with KiCad's Python. Adapted from the Streamer's `tools/kicad-pcb`.

| File | Purpose |
|---|---|
| `floorplan.py` | positions of the main parts, keep-out areas, labels |
| `place.py` | **rewrites a whole board** from the netlist |
| `pinopt.py` | chooses FPGA balls that reduce crossings |
| `route.py`, `router/router.cpp` | routes a placed board, adds the copper areas |
| `trial.sh` | routes with three settings at once and checks each |
| `drc.sh`, `rules.py`, `drop.py` | rule check, factory limits, +1V1 loss |

**Do not write to the project's board file with these once it has been edited by hand.** After schematic changes, use KiCad's *Update PCB from Schematic*. Routing differs slightly on every run.
