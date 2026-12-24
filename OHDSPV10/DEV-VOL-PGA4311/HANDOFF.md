# Handoff – differential volume control

Last updated 2026-12-24.

## 1. Where things are

- Board folder `OHDSPV10/DEV-VOL-PGA4311/`, project `KiCad-Project/VOL-PGA4311.kicad_pro`.
- The first version is merged into `main`. The redrawn schematic is on branch `claude/volume-control-schematic-tidy`. Commit or push only when asked.
- New library parts came from `tools/kicad-gen/addstock_volume.py`. It has already been run.

## 2. Phase

- [x] Generator phase: sheets are made by `gen/sheets/*.py`. Change the scripts, not the `.kicad_sch` files.
- [ ] Hand-edit phase.

## 3. Sheets

| Sheet | Refs | Script |
|---|---|---|
| Power | 2xx | `power.py` |
| Audio_12, Audio_34 | 3xx, 4xx | `audio_12.py`, `audio_34.py` (shared code in `parts.py`) |
| Audio_IO | 5xx | `audio_io.py` |
| Controller | 6xx | `controller.py` |
| Monitor | 7xx | `monitor.py` |
| Interface | 8xx | `interface.py` |

The sheets are drawn in the V1 style with `gen/draw.py`: every part and wire has a position in the script. The redraw changed no part, value or net, so the PCB still matches.

Last check: ERC 0/0, `lint.py` 0 faults, no split or merged nets, `gen/check_design.py` passes, PCB 0 errors with 0 differences from the schematic.

## 4. Checks

```sh
sh gen/check.sh                 # ERC and nets
python gen/lint.py KiCad-Project/*.kicad_sch   # overlapping text, sideways power symbols
python gen/check_design.py      # pins, audio path, voltages, footprints
sh pcb/drc.sh KiCad-Project/VOL-PGA4311.kicad_pcb
```

## 5. Next steps

1. Review the schematic and layout.
2. Close the open items in Design-Notes section 9 and the list in PCB-Layout.
3. Write the controller and monitor firmware.
