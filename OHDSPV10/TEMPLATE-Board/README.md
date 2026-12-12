# OHDSP V10 board template

A starting point for new OHDSP V2/V10 boards. It contains:

- a KiCad 10 project linked to `kicad-libs-v10`;
- a Python generator that draws wired schematics from a parts-and-nets description;
- check scripts (ERC, net verification, connector list);
- document templates.

It ships with two example sheets:

| Page | Sheet | Example of |
|---|---|---|
| 2 | `Power_3V3` | ST1S40 3.3 V / 3 A buck from VIN_DC, with GPIO enable (the V1 CoreOne / Streamer circuit) |
| 3 | `Headers` | one V2 I2S 2×8 header with 0 Ω clock-source links, one V1-style SPI 2×6 and one I2C 2×4 control header |

## Start a new board

From the repository root (Git Bash or PowerShell):

```sh
python OHDSPV10/TEMPLATE-Board/gen/new_board.py DEV-MyBoard MyBoard "OHDSP V10 My Board"
```

This creates `OHDSPV10/DEV-MyBoard/` with its own copy of `gen/` and these documents. The KiCad project is named `MyBoard`, and new UUIDs are assigned. The template folder is not changed. Then:

1. Edit `DEV-MyBoard/gen/board.py`: set the title and revision, the `SHEETS` list, and add any extra libraries.
2. Edit, copy or delete the example scripts in `gen/sheets/`. `_skeleton.py` is a blank, commented starting point.
3. Generate and check:

   ```sh
   python OHDSPV10/DEV-MyBoard/gen/generate.py
   sh OHDSPV10/DEV-MyBoard/gen/check.sh
   ```

4. Open `KiCad-Project/MyBoard.kicad_pro` in KiCad 10.
5. Fill in `Design-Notes.md`, `CONNECTORS.md` and `HANDOFF.md`.
6. To get the pin tables, run `python gen/connectors.py`. It writes `CONNECTORS-netlist.md`.

The board folder must sit at `OHDSPV10/<folder>/`, because the library tables point to `../../../kicad-libs-v10`. If it lives elsewhere, change `LIBS` in `board.py`.

## Hand editing and overwrites

The generator never silently overwrites a hand-edited sheet. Every file it writes is hashed in `gen/generated.json`, and a file that changed since then is refused unless you pass `--force`. When the design moves to editing in KiCad, see "Ending the generator phase" in [gen/README.md](gen/README.md).

## Files

| Path | What |
|---|---|
| `KiCad-Project/` | KiCad 10 project. No `.kicad_pcb` is included: KiCad creates one when you first open the PCB editor |
| `gen/` | generator and checks; see [gen/README.md](gen/README.md) for every script and whether it writes files |
| `Design-Notes.md` | template: spec, decisions, pin allocation, power budget, open items |
| `CONNECTORS.md` | template: readable connector reference (hand-written) |
| `CONNECTORS-netlist.md` | generated pin tables (`gen/connectors.py`); do not edit |
| `HANDOFF.md` | template: everything a new session or person needs to continue |

A full worked example is the Streamer board in `OHDSPV10/DEV-Streamer-STM32MP257F/`. It has 14 sheets made with the same generator, plus its own design notes, connector list and handoff file.
