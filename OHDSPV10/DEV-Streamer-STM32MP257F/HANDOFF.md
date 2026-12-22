# Handoff – OHDSP V10 Streamer (STM32MP257F)

This file lets a new session (or a person) pick up the Streamer board without the earlier chat history. Last updated 2026-12-22.

## 1. Where things are

| What | Where |
|---|---|
| Repository | https://github.com/pwzj/OHDSP_V2.git (main checkout `F:\OHDSP-CLAUDE-DEV`, branch `main`) |
| Working branch | `claude/streamer-schematics-cleanup-5aa80f` (worktree `F:\OHDSP-CLAUDE-DEV\.claude\worktrees\streamer-schematics-cleanup-5aa80f`) |
| Board folder | `OHDSPV10/DEV-Streamer-STM32MP257F/` |
| KiCad 10 project | `KiCad-Project/Streamer-STM32MP257F.kicad_pro` (root sheet plus 14 sub-sheets; the `.kicad_pcb` is placed and routed, see `PCB-Layout.md`) |
| Design decisions | `Design-Notes.md` (spec, I2S header, pin allocation, every sheet, power, libraries) |
| Connector pinouts | `CONNECTORS.md` |
| Generator scripts | `tools/kicad-gen/` (see §4) |
| Libraries | `kicad-libs-v10/` (all parts used are copied in; the project's `sym-lib-table` and `fp-lib-table` point there) |
| V1 reference designs | `OHDSP-V1-REL/` (all github.com/ohdsp repositories) |
| ST EV1 (MB1936) reference files | `Temp/` (in main) |
| Licences / README | repo root: CERN-OHL-S v2 (txt and pdf), TAPR OHL, `README.md` (commit cedcbdb, added by the owner) |

**Git state at handoff**

- `main` was at cec2f74 "Adding a template project" before the clean-up. It has everything from the earlier branch `claude/stm32mp257f-spotify-streamer-ffe463`.
- The working branch starts from cec2f74 and holds the 2026-12-22 schematic clean-up (all 14 sub-sheets redrawn in the V1 style, `neat.py` reworked, `lint.py` added). It was merged into local `main` by fast-forward on 2026-12-22; check `git status` for whether `main` has been pushed.

**Working rules from the owner**

- Commit or push only when asked.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- `GIT_TERMINAL_PROMPT=0 git push` works with the stored credential.
- Keep the owner's personal details out of anything sent to external services.

## 2. The board (brief)

- 100 × 100 mm streamer (Spotify Connect etc.) on an STM32MP257FAI3 (TFBGA436) with one DDR4 MT40A1G16 (16-bit) and an STPMIC25 PMIC laid out as on ST's EV1.
- 1× Gigabit Ethernet (RTL8211F + magjack), USB-A host, and USB-C device.
- microSD and 8-bit eMMC.
- M.2 Key E for Wi-Fi/BT over PCIe Gen2 x1.
- Raspberry Pi 40-pin header.
- 3 V1-style I2S headers, extended to 2×8 with 4 data lines each, plus 0 Ω clock-domain links.
- 4 SPI and 4 I2C control headers (V1 CoreOne pinout).
- TOSLINK S/PDIF input.
- 22.5792 MHz / 24.576 MHz audio oscillators feeding an MCLK fan-out.
- Power:
  - 7–18 V DC in (or 5 V on J102) → STPMIC25.
  - Two extra ST1S40 3.3 V bucks: +3V3_M2 for Wi-Fi and +3V3_AUX for the Pi header, audio and Ethernet.

## 3. Sheets

| Page | Sheet file | Refs | Generator | Content |
|---|---|---|---|---|
| 1 | `Streamer-STM32MP257F.kicad_sch` | – | `rootlayout.py` | root: sheet symbols on an A3 grid |
| 2 | `Power.kicad_sch` | 1xx | `power_sheet.py` | DC in, PTC, diode, 5 V buck/select, STPMIC25 and its rails |
| 3 | `DDR.kicad_sch` | 2xx | `ddr_sheet.py` | U1 unit 6 + MT40A1G16 (EV1 U29 mapping) |
| 4 | `Headers.kicad_sch` | 3xx | `hdr_sheet.py` | SPI J301–J304, I2C J305–J308 |
| 5 | `MPU_Power.kicad_sch` | 4xx | `mpu_power_sheet.py` | U1 unit 7 supply balls, decoupling, VBAT |
| 6 | `MPU_System.kicad_sch` | 5xx | `mpu_sys_sheet.py` | U1 unit 10: clocks, reset, boot, SWD, console |
| 7 | `MPU_GPIO.kicad_sch` | – | `gpio_sheet.py` (data in `gpio_alloc.py`) | U1 units 1–3, all GPIO to net labels |
| 8 | `Storage.kicad_sch` | 6xx | `storage_sheet.py` | microSD, eMMC |
| 9 | `PCIe_M2.kicad_sch` | 7xx | `m2_sheet.py` | U1 unit 5, M.2 Key E, DSC557 refclk |
| 10 | `Ethernet.kicad_sch` | 8xx | `eth_sheet.py` | RTL8211F, magjack, PHY rails |
| 11 | `Audio.kicad_sch` | 9xx | `audio_sheet.py` | I2S headers, oscillators, MCLK buffer, TOSLINK |
| 12 | `USB_UI.kicad_sch` | 10xx | `usb_sheet.py` | USB-A, USB-C, LEDs, user button |
| 13 | `Pi_Header.kicad_sch` | 11xx | `pi_sheet.py` | Pi 40-pin header |
| 14 | `MPU_Video_Unused.kicad_sch` | 12xx | `unused_sheet.py` | U1 units 4/8/9 (unused PHYs terminated) |
| 15 | `Power_3V3.kicad_sch` | 13xx | `pwr3v3_sheet.py` | two ST1S40 bucks: +3V3_M2, +3V3_AUX |

**Status at handoff**

- ERC on the whole project: 0 errors, 0 warnings.
- `verify.py` on all 14 sheets: no split or merged nets.
- `lint.py` on all 15 sheets: 0 overlaps.
- The 2026-12-22 clean-up changed the drawing only: same 569 nets, 552 parts, values, footprints and fields. 16 automatically named nets lost a `~` from their name (`Net-(C458-~-Pad1)` is now `Net-(C458-Pad1)`); their connections are the same.
- Symbol libraries, same date: the `~` pin names (old KiCad for "no name") in `OHDSP_V1_Symbols` are blank, and the STPMIC25, MT40A1G16, eMMC, DSC557, TOSLINK receiver and CS3318 symbols were enlarged so their pin names no longer overlap.

## 4. Scripts – read before running anything

All scripts are in `tools/kicad-gen/`. They need Python 3 and KiCad 10 (`C:\Program Files\KiCad\10.0`). `tools/kicad-gen/README.md` describes each one.

### 4a. DESTRUCTIVE – these overwrite files

> Once a sheet has been edited by hand in KiCad, **do not run its generator again**: it rewrites the whole `.kicad_sch` and every manual edit is lost. The same applies to the library and root scripts. When hand editing starts, the simplest safeguard is to delete or move the scripts in the first table (or the whole `tools/kicad-gen` folder). Git history keeps them.

| Script (arg) | Overwrites | Also changes |
|---|---|---|
| `power_sheet.py <repo>` | `Power.kicad_sch` | |
| `ddr_sheet.py <repo>` | `DDR.kicad_sch` | root: removes U1 unit 6, adds sheet symbol |
| `hdr_sheet.py <repo>` | `Headers.kicad_sch` | root: adds sheet symbol |
| `mpu_power_sheet.py <repo>` | `MPU_Power.kicad_sch` | root: removes unit 7 |
| `mpu_sys_sheet.py <repo>` | `MPU_System.kicad_sch` | root: removes unit 10 |
| `gpio_sheet.py <repo>` | `MPU_GPIO.kicad_sch` | root: removes units 1–3 |
| `storage_sheet.py <repo>` | `Storage.kicad_sch` | root |
| `m2_sheet.py <repo>` | `PCIe_M2.kicad_sch` | root: removes unit 5 |
| `eth_sheet.py <repo>` | `Ethernet.kicad_sch` | root |
| `audio_sheet.py <repo>` | `Audio.kicad_sch` | root |
| `usb_sheet.py <repo>` | `USB_UI.kicad_sch` | root |
| `pi_sheet.py <repo>` | `Pi_Header.kicad_sch` | root |
| `unused_sheet.py <repo>` | `MPU_Video_Unused.kicad_sch` | root: removes units 4/8/9 |
| `pwr3v3_sheet.py <repo>` | `Power_3V3.kicad_sch` | root |
| `rootlayout.py <repo>` | root `Streamer-STM32MP257F.kicad_sch` layout | |
| `buildlibs.py <kicad-libs-v10>` | `OHDSP_PWR_V10.kicad_sym`, `OHDSP_IC_Power.kicad_sym` | |
| `stocklibs.py <kicad-libs-v10>` | `OHDSP_Discretes`, `OHDSP_Connectors`, footprint libs | run as a script only |
| `extract_fp.py <pcb> <outdir> REF=Name…` | footprints in `<outdir>` | |

Each sheet script also writes `<name>_expected.json` next to itself (git-ignored). That file is the intended connection list for `verify.py`.

The sheet scripts are the specification of each sheet: they hold every part, value, LCSC/MPN field and pin-to-net connection. Keep them in git history even after hand editing starts. They are the record of what was intended.

### 4b. Safe – library code and checks (write nothing in the project)

| File | Role |
|---|---|
| `schgen.py` | `Sheet` / `Lib` classes: symbol loading, parts, labels, power symbols, no-connects, writing `.kicad_sch` |
| `neat.py` | `NeatSheet(Sheet)`, the layout pass all sheet scripts use: wired passive clusters, decoupling banks, fan-outs, collision checks, packing, paper size. `NEAT_DEBUG=1` prints route fallbacks |
| `lint.py [-v] <sheet.kicad_sch> ...` | read-only legibility check: text over text, wires or bodies, sideways power symbols, pin names that collide inside a symbol. It estimates text sizes, so look at a render too |
| `sx.py` | S-expression parser and helpers |
| `symgen.py` | symbol builder used by the library scripts |
| `rootsheet.py` | helper that adds sheet symbols to the root (called by the sheet scripts) |
| `gpio_alloc.py` | data only: the pin allocation (148 used, 24 free). Every alternate function was checked against ST pin data |
| `verify.py <x_expected.json>` | compares `pwr.net` (netlist next to it) with the expected connections; reports split and merged nets |
| `check.sh <Sheet> "<prefixes>"` | ERC + netlist + `verify.py` + PNG render; writes only git-ignored scratch files in `tools/kicad-gen` |
| `v1power.kicad_sym` | V1 `power.lib` converted; input to `buildlibs.py` |

### 4c. Regenerate-and-check recipe (generator phase only)

Run these in Git Bash, from the repo root.

1. Regenerate one sheet (this overwrites it):

   ```sh
   python tools/kicad-gen/pwr3v3_sheet.py .
   ```

2. If you added a new sheet, fix the root layout:

   ```sh
   python tools/kicad-gen/rootlayout.py .
   ```

3. Check the result:

   ```sh
   sh tools/kicad-gen/check.sh Power_3V3 "pwr3v3"
   ```

   Expect `ERC messages: 0 Errors 0 Warnings 0` and `split {} merged {}`. Then check for overlaps (expect `total 0`):

   ```sh
   python tools/kicad-gen/lint.py -v OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/*.kicad_sch
   ```

   A full regeneration of all sheets takes about 30 s.

**Coding conventions in the sheet scripts**

- Nets in `power_nets` become power symbols.
- Nets in `rail_nets` are supplies local to one sheet (e.g. `PI_3V3`). They are laid out like power rails but drawn as net labels.
- Nets in `global_nets` become global labels.
- `sh.text(..., near="U801")` keeps a note or heading with that part.
- `'NC'` becomes a no-connect.
- Anything else becomes a local label, and only where the net leaves its cluster.
- Passives are R, C, L, D, F and FB with 2 pins. They attach to the anchor IC or connector pin they serve.
- Use `sh.pwr_flag(net)` for ERC power flags.
- Never call `wire`/`label` directly; `neat.py` raises an error if you do.

## 5. Open items before / during layout

1. **J701 M.2 Key E footprint** is not assigned. Make or import a 2230 Key E socket footprint.
2. **Boxed 2×8 I2S header footprint** (`CONN_DIL_2X8_BOX_1MM`) is not made; J901–J903 use the unboxed `CONN_DIL_2X08`. Also open: should V1 2×5 cables fit? See `Design-Notes.md` §3.
3. **Audio oscillators** need a part with a true tri-state OE for the 22.5792/24.576 MHz select.
4. **RTL8211F straps** were chosen from Realtek pin names. Check them against the datasheet (PHY address, RGMII delays, LED mode).
5. **DSC557 refclk terminations** and the **eMMC ball map** need checking against their datasheets.
6. **VIN margin:**
   - About 28 W worst case.
   - The 2 A PTC F101 and the B340A D101 are marginal below about 12 V.
   - Either specify a 12 V adapter or use a 3 A-hold PTC and a larger diode.
7. **BUCK7 (+3V3 on the PMIC)** now feeds only its own output parts, after the split to Power_3V3. Disable it in PMIC NVM, or move loads back to it.
8. **Board area is tight** for 100 × 100 mm. See `Design-Notes.md` §6.
9. **Template project:** `TEMPLATE-Board` still has the older sheet layout (`lint.py` reports 13 overlaps, ERC 15 `isolated_pin_label`). Its symbols do match the current libraries.
10. **Still unconfirmed for STM32MP25:** SAI internal sync (`SYNCIN`). The 0 Ω links make the board work without it.

## 6. Suggested next steps

1. Work on the branch. Merge it into `main` when you want `main` to have the handoff docs.
2. Decide whether the generator phase is over:
   - If yes, remove or move the destructive scripts (§4a) and edit the sheets in KiCad from now on.
   - If no, change the sheet scripts and regenerate, then run `check.sh`.
3. Close the footprint gaps (items 1–2 above), then assign footprints and run *Update PCB from Schematic*.
4. Board outline 100 × 100 mm and stackup. Check the EV1 (MB1936) stackup in `Temp/` before choosing a layer count; the DDR4 and TFBGA436 fan-out will need more than 4 layers.
