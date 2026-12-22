# Handoff – Tile DSP (ECP5 + STM32G0B1)

This file lets a new session, or a person, continue without the earlier chat history. Update it at the end of each working session. Last updated 2026-12-22.

## 1. In short

An open audio DSP to replace the V1 DSP-ADAU1452 board and SigmaStudio. Many small, identical DSP "tiles" run in a Lattice ECP5 FPGA, built with open tools, and a Windows program loads and tunes the designs. It is a new design, **deliberately not a copy** of the ADAU1452. "Tile DSP" is a working name.

| Part | State |
|---|---|
| DSP tiles, bus, host link (HDL) | Working in simulation, bit-exact |
| FPGA builds | 16 tiles on the 85F and 12 on the 45F meet timing, as ULX3S images |
| PC tool (C#, command line) | Working against the simulated FPGA |
| ULX3S development board version | Images build. **Never run on a real board; the owner does not have one yet** |
| Schematic guide, FPGA and STM32 pin plans | Written, FPGA pins checked with the tools |
| Schematic, PCB | Not started |
| STM32 firmware | Not started |
| FIR, delay (SDRAM), TDM, S/PDIF logic | Not started |
| Mixing, delays and limiters in the PC tool; GUI | Not started |
| Rust version | Not started |

## 2. Where things are

Repository: https://github.com/pwzj/OHDSP_V2.git, branch `main`. Everything is in `OHDSPV10/DEV-DSP-ECP5/`:

| Path | What |
|---|---|
| `Design-Notes.md` | Specification: decisions, architecture, budgets, plan, results |
| `Interface-Spec.md` | PC to board protocol |
| `Schematic-Design.md` | How to draw the revision A board, sheet by sheet |
| `CONNECTORS.md` | Planned connector pinouts |
| `FPGA-Pins-RevA.csv` | FPGA pin list (generated) |
| `Getting-Started-ULX3S.md` | Loading and first test on a ULX3S |
| `build.py` | One-command FPGA build |
| `hdl/` | `mul36`, `tile`, `dsp_core`, `control`, `dsp_system`, `audio_ports`; `floorplan.py` |
| `hdl/boards/` | `ulx3s.sv` and `.lpf`; `reva_pins.py` (**edit this**) and the generated `reva.lpf` |
| `sim/` | Tests and their testbenches |
| `software/TileDsp/` | C# compiler, simulator, device link, command line |
| `software/examples/` | Two example designs |

Useful elsewhere in the repository:

| Path | What |
|---|---|
| `OHDSPV10/TEMPLATE-Board/` | V10 KiCad template and schematic generator |
| `OHDSPV10/DEV-Streamer-STM32MP257F/` | Source of the bucks, clock circuit and header pinouts |
| `kicad-libs-v10/` | Shared KiCad libraries |
| `OHDSP-V1-REL/OHDSP/DSP-ADAU1452/` | The V1 board this replaces |

**Git state.** `main` is at `1b9f90d`, which includes the ULX3S version. The work was done in the worktree `.claude/worktrees/adau1452-fpga-opensource-ba918f`, branch `claude/adau1452-fpga-opensource-ba918f`. This file, the schematic documents and the revision A pin plan were added after that commit: run `git status` and `git log` to see whether they have been committed and pushed.

## 3. Tools on this PC

| Tool | Where |
|---|---|
| OSS CAD Suite 2026-12-21 | `F:\FPGA-Tools\oss-cad-suite` |
| .NET 10 SDK, Python 3, KiCad 10 | installed |
| `fujprog` (loads a ULX3S) | in the OSS CAD Suite, but **does not start until FTDI's USB driver is installed** |
| Rust, ARM GCC | not installed. Ask the owner before downloading |

In Git Bash, first:

```sh
export PATH=/f/FPGA-Tools/oss-cad-suite/bin:/f/FPGA-Tools/oss-cad-suite/lib:$PATH
cd OHDSPV10/DEV-DSP-ECP5
```

| Task | Command | Time |
|---|---|---|
| Test one tile | `python sim/tile_test.py` | under 2 min |
| Test the protocol | `python sim/link_test.py` | under 2 min |
| Test the ULX3S design | `python sim/board_test.py` | about 30 s |
| Test PC tool and FPGA together | two commands in `software/README.md` | 1–3 min |
| Check the revision A pins | `python hdl/boards/reva_pins.py --check` | under 2 min |
| Build a ULX3S-85F image | `python build.py --device 85 --tiles 16` | 15–45 min |
| Build a ULX3S-45F image | `python build.py --device 45 --tiles 12` | 10–30 min |

Each place-and-route run needs about 1.5 GB of memory. `build.py` runs two at once. Images go to `build/`, which is not in git.

## 4. Decisions made, and by whom

| Decision | By |
|---|---|
| FPGA with an open toolchain, plus Windows software | owner |
| Must look and work like something new, not an ADAU1452 copy | owner |
| Separate STM32G0B1 controller | owner, from options offered |
| C# for the main software; Rust in parallel, to help the owner learn it | owner |
| Buffer the host link instead of reading in one clock | owner's idea; it fixed the slowest path |
| ULX3S as the first real board | owner chose a development board; the ULX3S was our suggestion |
| Tiles, 36-bit audio, state-variable filters, frame bus | ours; reasons in Design-Notes.md §1–§6 |
| Schematic parts and pins | ours, **not yet reviewed by the owner** |

**Working rules:**

- Commit and push only when the owner asks. Never force-push.
- Ask before downloading software.
- Keep the owner's personal details out of anything sent outside.
- Explain things in plain language.

## 5. Things learned the hard way

- **Yosys merges identical registers from different tiles**, which wrecks timing. `keep_hierarchy` on the tile prevents it.
- **nextpnr sometimes hangs or loops on the last few connections.** `build.py` detects both and tries another seed. Do not switch to `--router router2`: it finishes, but the result is much slower.
- nextpnr says "FAIL at 110 MHz" even for good builds. 110 is a deliberately strict target; the need is 98.304 MHz (98.333 on the ULX3S).
- Signals that go to many registers across the chip need a register of their own. This limited the first ULX3S builds.
- Icarus Verilog accepts `output logic a = 0, b = 0`; Yosys does not. Run synthesis as well as simulation.
- For the design to use the flash after loading, the pin file needs `MASTER_SPI_PORT=DISABLE`. The ULX3S file has `ENABLE`, so change it there if that board is ever to store projects.
- The board template's `new_board.py` refuses to write into a folder that exists.

## 6. What has not been proven

- Nothing has run on hardware: not the serial link at 2 Mbaud, not real converters, not sound quality.
- The speeds are the tools' worst-case estimates.
- The FPGA's working current is unknown.
- 21,000 tile outputs match the reference; gate G2 asks for 1 million samples.
- The SDRAM, S/PDIF and revision A pins are planned, with no logic written for them.
- Lattice's current strap and hardware notes could not be read. The values used are from the 2014 note.

## 7. Next steps

**A. Draw the schematic**

1. Have the owner review the parts and features in Schematic-Design.md.
2. Copy the missing symbols and footprints into `kicad-libs-v10` (its §3).
3. From the repository root, create the project in a new folder:

   ```sh
   python OHDSPV10/TEMPLATE-Board/gen/new_board.py DEV-DSP-ECP5-RevA DSP-ECP5-RevA "OHDSP V10 Tile DSP"
   ```

4. Draw in this order: power, FPGA supplies and flash, controller, clocks, I2S headers, then the rest.
5. Work through the checklist and open items in its §13.

**B. Prove it on a development board** (gate G3, needed before ordering a PCB)

1. The owner gets a ULX3S with the 85F, and I2S converters.
2. Follow Getting-Started-ULX3S.md.
3. Measure the FPGA's core current while running 16 tiles, then finish the 1.1 V supply design.

**C. Software, no hardware needed**

1. Mixing, delays and limiters. Offered to the owner, not answered yet. Limiters need new tile instructions.
2. Run the 1 million sample test (gate G2).
3. Start the Rust version with fixed-point rounding and saturation. Needs permission to install Rust.
4. STM32 firmware can start on a Nucleo-G0B1RE.

**Questions for the owner**

- Is S/PDIF input with a rate converter wanted on revision A? The chip costs about $17.
- Is 32 MB of SDRAM wanted now, before its logic exists? It adds cost and layout work, but could not be added later.
- Name, and licences for the HDL and software (Design-Notes.md §17).
