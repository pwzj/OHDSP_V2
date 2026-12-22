# kicad-pcb

Scripts that built the first Streamer placement. Run from the repo root with KiCad 10's Python (`C:\Program Files\KiCad\10.0\bin\python.exe`).

| Script | Effect |
|---|---|
| `place.py <repo> <netlist> <ev1.json> <out.kicad_pcb>` | **DESTRUCTIVE**: rewrites the output board from the netlist. Do not point it at the project board once that has been edited or routed by hand; use *Update PCB from Schematic* instead |
| `mkfootprints.py <repo>` | **DESTRUCTIVE**: rewrites `M2_KeyE_Socket_2230` and `CONN_DIL_2X8_BOX_1MM` |
| `floorplan.py` | data: board size, positions of the main parts, keep-out areas |
| `stackup.py <repo>` | rewrites only the stackup block and net classes; placement and routing are kept. Overwrites net classes edited by hand |
| `ev1_seeds.py <repo> <ev1.json>` | reads ST's EV1 board, writes its part positions to JSON |

The netlist comes from `kicad-cli sch export netlist --format kicadsexpr`.

`route/` holds the scripts that routed everything except the DDR4.
