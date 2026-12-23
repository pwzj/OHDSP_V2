# OHDSP V10 Tile DSP, revision A (ECP5)

KiCad 10 project for the first Tile DSP board: a small four-layer board that is also the development board.

| What | Where |
|---|---|
| Schematic | `KiCad-Project/DSP-ECP5-RevA.kicad_pro` |
| Why each circuit is the way it is | [Schematic-Design.md](../DEV-DSP-ECP5/Schematic-Design.md), the design guide |
| Connector pinouts | [CONNECTORS.md](../DEV-DSP-ECP5/CONNECTORS.md), and `CONNECTORS-netlist.md` made from the netlist |
| FPGA code, PC tool, FPGA pin list | [DEV-DSP-ECP5](../DEV-DSP-ECP5/) |
| State of the work and what is next | [HANDOFF.md](HANDOFF.md) |

The sheets are made by the scripts in `gen/`. Change the scripts, not the `.kicad_sch` files, until the board moves to hand editing (see [gen/README.md](gen/README.md)).

```sh
python OHDSPV10/DEV-DSP-ECP5-RevA/gen/generate.py       # draw all sheets
sh OHDSPV10/DEV-DSP-ECP5-RevA/gen/check.sh              # KiCad's checks, and netlist against the scripts
python OHDSPV10/DEV-DSP-ECP5-RevA/gen/check_design.py   # netlist against the pin list, design guide and footprints
```
