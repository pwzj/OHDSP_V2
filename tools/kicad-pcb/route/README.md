# Streamer routing

Routes everything except the DDR4 (see `../ddr`). Research-grade scripts: they were run step by step, not as one command, and expect their files in `$WORK/rt`. None of them writes to the project board.

| File | Purpose |
|---|---|
| `router.cpp` | grid router (0.1 mm) with rip-up. `g++ -O3 -std=c++17 -march=native -mthreads -static`, Windows only, about 1 GB of memory |
| `tweak.py`, `prep.sh` | apply `moves.json` to the DDR4-only board (commit 030c982) |
| `s1.py` | differential pairs -> `pairs.json` |
| `u1plan.py` | via sites under the processor and rear capacitors -> `u1_vias.json` |
| `s2.py`, `go.sh` | all other nets -> `solution.json.gz`; `INITJ` restarts from an earlier solution |
| `post.py`, `zones.py`, `stitch.py`, `write.py`, `prune.py`, `fin2.sh` | widen tracks, supply areas, extra vias, write a new board, run DRC |
| `check.py`, `power.py`, `lengths.py`, `dr.py` | connectivity, voltage drop, lengths, DRC summary |

`dump.py` writes a board to JSON; `dumpz.py` is the same with zone fills. Python needs numpy, scipy, shapely and pillow; `write.py`, `tweak.py` and `dumpz.py` need KiCad 10's Python.
