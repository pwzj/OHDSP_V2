# gen/ – schematic generator for this board

Each sheet is described in Python: the parts, values, MPNs, and which net each pin connects to. On this board the scripts also place every part and wire on the sheet, in the V1 drawing style (`draw.py`). The scripts are useful while a design is still changing. Once you start editing in KiCad, the KiCad files become the master copy (see "Ending the generator phase").

Requirements:
- Python 3.
- KiCad 10. The scripts look for `kicad-cli` at `C:\Program Files\KiCad\10.0\bin\kicad-cli.exe`, or on PATH; set `KICAD_CLI` to override.
- `pdftoppm`, only for PNG renders.

Run everything from the repository root or from the board folder. Paths are worked out from the script location.

## Scripts that write project files – guarded

These overwrite files in `KiCad-Project/`. Each write is **guarded**: `generated.json` holds a hash of every file the generator wrote. A file that changed since then, for example because it was edited and saved in KiCad, is **refused** and nothing is written. Add `--force` to overwrite it anyway; that loses the hand edits.

| Script | Writes | Guarded |
|---|---|---|
| `generate.py [--force]` | runs `make_project.py`, then every script in `board.SHEETS`, in order; stops at the first refusal | yes |
| `make_project.py [--force]` | root `<BOARD>.kicad_sch` (sheet symbols from `board.SHEETS`) | yes |
| | `<BOARD>.kicad_pro`, `sym-lib-table`, `fp-lib-table` | created only if missing, never overwritten |
| `sheets/<name>.py [--force]` | `KiCad-Project/<Name>.kicad_sch` and `expected/<Name>.json` | yes |

## Scripts that write only outside the KiCad project

| Script | Writes |
|---|---|
| `check.sh [Sheet]` | `out/` only (git-ignored). Runs ERC, exports the netlist, runs `verify.py` on every `expected/*.json`, and optionally renders a sheet to PNG |
| `verify.py <net> <expected.json…>` | nothing. Reports **split** nets (should connect but don't) and **merged** nets (shorts); exit code 1 if either is found |
| `lint.py [-v] <sheets>` | nothing. Counts overlapping text, text on parts or wires, and sideways power symbols. Aim for `total 0` |
| `compare.py <old.net> <new.net>` | nothing. Compares two exported netlists: parts, fields, UUIDs, nets. Use it after a redraw that must not change the circuit |
| `connectors.py [--also=U5,…]` | `../CONNECTORS-netlist.md` (overwritten each run) and `out/board.net`. Lists every J/P/JP/SW/CN pin, following series parts and 0 Ω options to the named net |
| `pins.py <Lib:Symbol>` | nothing. Prints a symbol's pin numbers, names and types |
| `new_board.py <Folder> <Project> ["Title"]` | a new `OHDSPV10/<Folder>/` (refuses if it exists). Does not touch this folder |

## Library code and data (not run directly)

| File | Role |
|---|---|
| `board.py` | **edit this**: project name, title, sheet list, library tables |
| `common.py` | `new_drawing()`, `new_sheet()`, `finish()`, stable UUIDs, the overwrite guard |
| `schgen.py` | KiCad 10 schematic writer (symbols, labels, power symbols, no-connects) |
| `draw.py` | hand-placed sheets, used by all seven sheets here: parts, wires, labels and supplies on a 1.27 mm grid |
| `parts.py` | this board's part values and footprints, and shared circuits (supply ladder, STM32, audio sheet) |
| `neat.py` | automatic layout, for sheets that start with `new_sheet()`; `draw.py` builds on it: wired passive groups, decoupling banks, fan-outs, collision checks, paper size |
| `sx.py` | S-expression reader/writer |
| `base.kicad_pro` | KiCad 10 project settings (ERC rules, text sizes) copied into new projects |
| `uuids.json` | stable UUIDs for the root, the sheets, the files and every part. **Keep in git**: KiCad's annotation and the link from PCB footprints to symbols depend on them |
| `generated.json` | overwrite-guard hashes. **Keep in git** |
| `expected/*.json` | intended pin→net list per sheet. **Keep in git**: `verify.py` can still check a hand-edited schematic against the original intent |
| `sheets/*.py` | one script per sheet. `_skeleton.py` is a blank, commented starting point |

## Changing a sheet on this board

Positions are in steps of 1.27 mm, x to the right and y down.

```python
sh = new_drawing('Name', power_nets=RAILS, global_nets={'HOST_SDA'})
k = Kit(sh)
k.res('R803', 'X_SDA', 'HOST_SDA', '47R', 92, 61, 'l')     # centre at (92, 61), first net on the left
sh.w('J801.2', 'R803.1')                                   # wire from pin to pin; points can also be (x, y)
sh.port('HOST_SDA', 112, 61)                               # name of a net shared with other sheets
```

Wires must be drawn: stating a net does not connect it. `verify.py` compares the stated nets with what the wires really connect.
Positive supplies point up; GND and negative supplies point down.

## Writing a sheet with automatic layout

1. Copy `sheets/_skeleton.py` to `sheets/<name>.py`.
2. Add `('<Name>', '<name>.py')` to `board.SHEETS`.
3. List the parts:

   ```python
   sh = new_sheet('Name', power_nets={'GND', '+3V3'}, global_nets={'SPI2_SCK'})
   sh.part('OHDSP_V1_Symbols:R', 'R401', 0, 0, {1: '+3V3', 2: 'SPI2_SCK'}, value='10K',
           fields={'Footprint': 'OHDSP-Passives:R_0402_1005Metric', 'MPN': 'RC0402FR-0710KL'})
   sh.pwr_flag('+3V3')        # only if no IC output pin drives the net
   finish(sh, 'Name')
   ```

How nets are drawn:

| Net | Drawn as |
|---|---|
| in `power_nets` | power symbol; the name must exist in `OHDSP_PWR_V10` |
| in `global_nets` | global label, used between sheets |
| `'NC'` | no-connect flag |
| anything else | wired on the sheet, with a local label only where the net leaves its group |

Other rules:

- Two-pin R/C/L/D/F/FB parts are drawn beside the pin they serve. Every other part is placed as a block.
- `bus=True` on a part joins neighbouring pins that are on the same net (for example connector GND rows, or IC VIN pairs).
- The coordinates passed to `part()` are ignored. Part order sets reading order.
- The first `sh.text()` with size 2.5 or more becomes the sheet title. Other notes are placed near the closest block.
- Refs: page N uses N00–N99.
- Any part you use must be in `kicad-libs-v10`. Add new parts there first, then reference them as `Lib:Name`.

Then run:

```sh
python gen/generate.py
sh gen/check.sh <Name>
```

The template examples give 0 ERC errors. Their 15 `isolated_pin_label` warnings come from example signals that would go to an MCU sheet this template doesn't have. On a real board, aim for 0 errors and 0 warnings, and `split none, merged none` for every sheet.

## Ending the generator phase

When you start editing sheets in KiCad:

1. The guard already stops accidental overwrites. To rule them out completely, delete `generate.py`, `make_project.py` and `sheets/`. Git history keeps them.
2. Keep `check.sh`, `verify.py`, `expected/`, `connectors.py`, `sx.py` and `common.py`/`board.py`. They still check the hand-edited schematic against what was intended, and still produce the connector list.
3. Expect `verify.py` to report the nets you change on purpose. Update `expected/<Name>.json` by hand when an intended connection changes.
