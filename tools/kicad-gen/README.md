# kicad-gen

Scripts used to build the V10 libraries and the Streamer Power sheet. Run them with Python 3 and KiCad 10's `kicad-cli`.

- `buildlibs.py <kicad-libs-v10>` regenerates `OHDSP_PWR_V10` (from `v1power.kicad_sym`, which is V1 `power.lib` converted, plus the V10 rails) and `OHDSP_IC_Power` (STPMIC25APQR, ST1S40IPUR).
- `extract_fp.py <board.kicad_pcb> <outdir> REF=Name ...` copies footprints out of a board file. It was used on ST's MB1936 PCB.
- `power_sheet.py <repo root>` regenerates `OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/Power.kicad_sch`. **This overwrites any manual edits to that sheet.** Once you start editing the sheet by hand in KiCad, stop using this script for it.
- `ddr_sheet.py <repo root>` regenerates `DDR.kicad_sch` (one MT40A1G16 on lanes 0/1, mapping from EV1 U29) and removes U1 unit 6 from the root sheet. `hdr_sheet.py <repo root>` regenerates `Headers.kicad_sch` (4 SPI + 4 I2C headers) and adds its sheet symbol to the root once. The same overwrite warning applies to both.
- `verify.py power_expected.json` checks a netlist exported to `pwr.net` (`kicad-cli sch export netlist --format kicadsexpr`) against the generator's intended connections.
