# kicad-gen

> **WARNING: most scripts here overwrite files.** Every `*_sheet.py` rewrites its whole `.kicad_sch`. `rootlayout.py`, `buildlibs.py` and `stocklibs.py` rewrite the root sheet or libraries. Once a sheet has been edited by hand in KiCad, do not run its generator again. To make that impossible, delete or move this folder; git history keeps it. The full destructive / safe list is in `OHDSPV10/DEV-Streamer-STM32MP257F/HANDOFF.md` §4.
>
> Safe (they write nothing in the project): `schgen.py`, `neat.py`, `sx.py`, `symgen.py`, `rootsheet.py`, `gpio_alloc.py`, `verify.py`, `check.sh`, `lint.py`.

Scripts used to build the V10 libraries and the Streamer Power sheet. Run them with Python 3 and KiCad 10's `kicad-cli`.

- `buildlibs.py <kicad-libs-v10>` regenerates `OHDSP_PWR_V10` (from `v1power.kicad_sym`, which is V1 `power.lib` converted, plus the V10 rails) and `OHDSP_IC_Power` (STPMIC25APQR, ST1S40IPUR).
- `extract_fp.py <board.kicad_pcb> <outdir> REF=Name ...` copies footprints out of a board file. It was used on ST's MB1936 PCB.
- `power_sheet.py <repo root>` regenerates `OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/Power.kicad_sch`. **This overwrites any manual edits to that sheet.** Once you start editing the sheet by hand in KiCad, stop using this script for it.
- `ddr_sheet.py <repo root>` regenerates `DDR.kicad_sch` (one MT40A1G16 on lanes 0/1, mapping from EV1 U29) and removes U1 unit 6 from the root sheet. `hdr_sheet.py <repo root>` regenerates `Headers.kicad_sch` (4 SPI + 4 I2C headers) and adds its sheet symbol to the root once. The same overwrite warning applies to both.
- `mpu_power_sheet.py <repo root>` regenerates `MPU_Power.kicad_sch` (U1 unit 7, every supply ball on its EV1 rail, decoupling, aux 0R feeds, VBAT diode-OR), removes unit 7 from the root and adds the sheet symbol once. Same overwrite warning.
- `mpu_sys_sheet.py <repo root>` regenerates `MPU_System.kicad_sch` (U1 unit 10: HSE/LSE clocks, reset, PMIC control, boot switch, SWD/JTAG and console headers), removes unit 10 from the root and adds the sheet symbol once. Same overwrite warning.
- `storage_sheet.py <repo root>` regenerates `Storage.kicad_sch` (microSD on SDMMC1, 8-bit eMMC on SDMMC2) and adds the sheet symbol once. Same overwrite warning.
- `m2_sheet.py <repo root>` regenerates `PCIe_M2.kicad_sch` (U1 unit 5: PCIe Gen2 x1 to an M.2 Key E socket, DSC557 refclk, USB PHY bias resistors), removes unit 5 from the root and adds the sheet symbol once. Same overwrite warning.
- `rootsheet.py` is the shared helper that adds sub-sheet symbols to the root.
- `stocklibs.py <kicad-libs-v10>` copies the KiCad 10 stock parts used here into `OHDSP_Discretes`, `OHDSP_Connectors` and the footprint libraries (flattening `extends`), and builds the eMMC and DSC557 symbols. It needs KiCad 10 installed at the default path.
- `eth_sheet.py`, `audio_sheet.py`, `usb_sheet.py`, `pi_sheet.py`, `unused_sheet.py` `<repo root>` regenerate Ethernet, Audio, USB_UI, Pi_Header and MPU_Video_Unused (the last also removes U1 units 4/8/9 from the root). Same overwrite warning.
- `pwr3v3_sheet.py <repo root>` regenerates `Power_3V3.kicad_sch` (two ST1S40 3.3 V bucks: +3V3_M2 and +3V3_AUX).
- `rootlayout.py <repo root>` sets the root sheet to A3 and places all sheet symbols on a grid in page order. Run it after adding a sheet.
- `gpio_sheet.py <repo root>` regenerates `MPU_GPIO.kicad_sch` from `gpio_alloc.py` (the single source of the pin allocation; every AF is checked against ST pin data before use). Unused pins get no-connects. Removes U1 units 1-3 from the root and adds the sheet symbol once. Same overwrite warning.
- `neat.py` (added 2026-12-12) is the layout pass every sheet script now uses (`from neat import NeatSheet as Sheet`). Scripts still only list parts and pin-to-net connections, plus `sh.pwr_flag(net)` for ERC flags; positions in the scripts are hints for reading order. On `write()` it:
  - draws passives next to the IC or connector pin they serve, with real wires: pull-ups, caps and dividers hang off a trunk wire (rails up, GND down), and series parts continue the trunk;
  - fans out clusters on closely spaced pins with non-crossing dog-legs, and draws single resistors in line on dense pin rows (DDR termination);
  - draws decoupling as wired banks under the IC that uses the rail, and anchor-less passive networks as clusters rooted at a net label;
  - adds a net label only where a net leaves its cluster (another cluster or another sheet);
  - collision-checks every placement against the bounding boxes of everything already drawn, then packs the blocks bottom-left on the smallest paper size that fits (A3 upwards). Notes travel with the nearest block.
  `kicad-sch-api` and `kicad-skip` were tried for this. Both parse the sheets, but neither places parts or routes around obstacles, so the layout is done here.
- `neat.py` rules since 2026-12-22, modelled on the V1 CoreOne sheets: GND pins join on one bus with one symbol, rails always point up and GND down, pull-ups and pull-downs hang as a comb from a shared bus, and series resistors sit in line with the value in the body. `rail_nets` marks sheet-local supplies, and `sh.text(..., near=ref)` ties a note to a part.
- `symgen.py` `ic()` adds rows above or below the side pins when upright top or bottom pin names would run into the side names.
- `lint.py [-v] <sheet.kicad_sch> ...` (added 2026-12-22) reports text over text, wires or bodies, sideways power symbols, and pin names that collide inside a symbol (fix those in the library). Read-only. Expect `total 0`.
- `schgen.py` `bus=True` only joins unbroken runs of same-rail pins (fixed 2026-12-11: earlier versions could bus past a pin of another rail and short it).
- `verify.py power_expected.json` checks a netlist exported to `pwr.net` (`kicad-cli sch export netlist --format kicadsexpr`) against the generator's intended connections.
- `check.sh <SheetName> "<expected prefixes>"` (added 2026-12-12) runs ERC on the whole project, exports the netlist, runs `verify.py` for each prefix, and renders the sheet to PNG. It writes only git-ignored scratch files in this folder. Example: `sh tools/kicad-gen/check.sh Audio "audio"`.
