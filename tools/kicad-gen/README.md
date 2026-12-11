# kicad-gen

Scripts used to build the V10 libraries and the Streamer Power sheet. Run them with Python 3 and KiCad 10's `kicad-cli`.

- `buildlibs.py <kicad-libs-v10>` regenerates `OHDSP_PWR_V10` (from `v1power.kicad_sym`, which is V1 `power.lib` converted, plus the V10 rails) and `OHDSP_IC_Power` (STPMIC25APQR, ST1S40IPUR).
- `extract_fp.py <board.kicad_pcb> <outdir> REF=Name ...` copies footprints out of a board file. It was used on ST's MB1936 PCB.
- `power_sheet.py <repo root>` regenerates `OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/Power.kicad_sch`. **This overwrites any manual edits to that sheet.** Once you start editing the sheet by hand in KiCad, stop using this script for it.
- `verify.py power_expected.json` checks a netlist exported to `pwr.net` (`kicad-cli sch export netlist --format kicadsexpr`) against the generator's intended connections.
