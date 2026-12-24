# OHDSP V10 – Tile DSP (ECP5 + STM32G0B1) – Specification

Status: draft 3, 2026-12-23. The tiles, frame bus, host link and PC tool work in simulation (§18). An image for a ready-made board builds, but nothing has run on hardware. No STM32 firmware or schematic exists yet; [Schematic-Design.md](Schematic-Design.md) is the guide for drawing one. New here? Start with [HANDOFF.md](HANDOFF.md). "Tile DSP" is a working name.

An open audio DSP board, programmed from an open Windows application. The V1 DSP-ADAU1452 is the performance benchmark. This design does not copy its architecture, instruction set, register map or software.

How sure each number is:

- **[V]** verified against a datasheet, tool source code or a test in this folder (sources in §15)
- **[E]** estimate or calculation, not yet built
- **[T]** target we have chosen

---

## 1. Decisions

| # | Decision | Reason |
|---|---|---|
| D1 | Lattice ECP5 LFE5U in caBGA-381 | Supported by Yosys/nextpnr/Trellis. The 45F and 85F share this package, so one PCB can take either |
| D2 | Users' designs are programs loaded into fixed DSP hardware | Loads quickly; users never need FPGA tools |
| D3 | Many small identical DSP tiles, not one fast core | Suits FPGA clock speeds; scales between the 45F and 85F |
| D4 | 36-bit audio and coefficients | Matches the FPGA's 18/36-bit multipliers and RAM; precision tested in §4 |
| D5 | State-variable filters (SVF) as the standard filter | Much lower rounding noise at low frequencies (§4) |
| D6 | STM32G0B1 controller, never in the audio path | Audio keeps running if the controller stops |
| D7 | No soft CPU in the FPGA | The STM32 does that job; saves RAM and logic |
| D8 | One clock domain first; external converter chip for asynchronous inputs | Sample rate conversion is the hardest block (§6.3) |
| D9 | Bit-exact simulator before hardware | It is the reference that the HDL is tested against |
| D10 | Build a small four-layer board of our own as the first hardware, without waiting for a ready-made one (2026-12-23) | The money goes into our own board. Mistakes in FPGA logic can be fixed by loading a new image; only power, start-up wiring, clocks and pinout are fixed in copper |

## 2. Targets

| Item | 85F build | 45F build |
|---|---|---|
| Tiles | 16 | 8 |
| Peak MAC rate at 48 kHz family [E] | 1.57 G/s (36×36) | 0.79 G/s |
| SVF filters per 48 kHz sample, upper limit [E] | 3,264 | 1,632 |
| Direct FIR taps per 48 kHz sample, shared [E] | 8,192 | 4,096 |
| Audio I/O | 16 serial data lines, each in or out; up to 64 channels in and 64 out | same |
| Sample rates | 44.1/48, 88.2/96, 176.4/192 kHz | same |
| Delay memory | 32 MB external SDRAM | same |

The ADAU1452 does 1.2 G MAC/s (64×32) and up to 3,072 biquads per sample [V]. At 96 kHz our per-sample figures halve, and at 192 kHz they quarter.

**Not in version 1:** the on-chip sample rate converter, PDM microphones, USB audio (the Streamer does this), SigmaStudio project import.

## 3. System overview

```
 Windows app ──USB──► STM32G0B1 ──UART + IRQ─► ┌────────────── ECP5 ──────────────┐
                        │  │  └──JTAG─────────►│ control ─► parameters, meters     │
        knobs, display ─┘  └─I2C─► ADC/DAC     │                                   │
        6 × analogue in                        │ I2S/TDM in ─► frame bus ─► I2S/TDM out
 Streamer / host ──SPI header─────────────────►│                ▲  ▲               │
 S/PDIF in ─► receiver + SRC chip ─► I2S ─────►│            tiles  FIR ─► S/PDIF out│
 Config flash ◄───────────────────────────────►│                    delay engine    │
 Clock oscillators ─► buffer ─► MCLK pins      └──────────────────────┬────────────┘
                                                                    SDRAM
```

The FPGA loads itself, then loads the default project, from its own flash. Neither step needs the STM32.

## 4. Number format

| Use | Format | Range | Resolution |
|---|---|---|---|
| Audio, filter states | 8.28 signed (36 bits) | ±128 (42 dB headroom) | −169 dBFS per LSB |
| Filter coefficients | 2.34 signed | ±2 | 5.8 × 10⁻¹¹ |
| Gains, mix coefficients | 8.28 signed | ±128 | 3.7 × 10⁻⁹ |
| Accumulator | 80 bits: 72-bit product + 8 guard bits | | |

- Inputs are 16, 24 or 32 bits. The input bit depth is mapped so that full scale is ±1.0.
- Outputs saturate at ±1.0, then round to 24 bits with TPDF dither (can be turned off).
- Values round once, when they leave the accumulator. Storing always saturates; it never wraps.

### Test result

`sim/filter_precision.py` compares filter structures with an 80-bit reference. The signal is two tones at −12 dBFS peak in total. RMS error in dBFS (lower is better):

| Filter, sample rate | 32-bit biquad | Biquad, 64-bit feedback | 36-bit biquad | **36-bit SVF** |
|---|---|---|---|---|
| Peak 20 Hz Q10, 48 kHz | −69 | −155 | −96 | **−166** |
| Low-pass 80 Hz, 48 kHz | −100 | −155 | −125 | **−158** |
| Low-pass 20 Hz, 48 kHz | −84 | −155 | −106 | **−151** |
| Peak 20 Hz Q10, 192 kHz | −39 | −155 | −76 | **−161** |
| Low-pass 20 Hz, 192 kHz | −52 | −155 | −90 | **−146** |

- The 36-bit SVF stays below the noise of a dithered 24-bit output (−144.5 dBFS) in all 12 cases tested. The closest is the 20 Hz low-pass at 192 kHz, with a margin of only 1 dB. No double-precision mode is needed for a single filter.
- 36 bits alone is not enough: the filter structure matters more. Direct-form biquads must not be used at low frequencies.
- Coefficient rounding is also negligible. A 10 Hz pole at 192 kHz lands at 9.994 Hz (exact), against 7.45 Hz for a biquad with 8.24 coefficients.
- The biquad columns are textbook structures, not measurements of an ADAU1452.
- Still to test: long filter chains, and sounds that change while filters are being adjusted. If chains prove noisy, four extra state bits improve every case by at least 8 dB.

## 5. DSP tiles

### 5.1 Resources per tile

| Block | Size | Block RAMs (18 Kbit) |
|---|---|---|
| Program | 1,024 × 36 | 2 |
| Data (states, temporaries) | 1,024 × 36, one read + one write per cycle | 2 |
| Coefficients | 2 banks × 1,024 × 36 | 4 |
| MAC | one 36×36 per cycle | 4 multipliers |
| **Total** | | **8 block RAMs, 4 multipliers** |

- The core clock is 2,048 × the base rate: 98.304 MHz (48 kHz family) or 90.3168 MHz (44.1 kHz family).
- The datasheet limit for a fully registered 36×36 multiply is 225 MHz [V], so the multiplier has margin. The open tools reach the core clock with 16 and 18 complete tiles; see §18.

### 5.2 Program model

- The program runs once per sample from address 0 to `END`. There are no data-dependent branches, so run time is fixed and known when compiling.
- `REP` repeats a block with automatically increasing addresses, so a bank of filters needs only one copy of the code.
- Conditional behaviour uses select, minimum and maximum operations, not branches.
- Four accumulators let the compiler interleave independent channels and hide pipeline delay.
- If a program overruns its frame, the tile outputs silence and raises a fault. The compiler must make this impossible.

### 5.3 Instruction word (36 bits)

As used in the prototype, `hdl/tile.sv`:

| Bits | Field | Meaning |
|---|---|---|
| 35 | `st` | store the result, rounded and saturated |
| 34–31 | `op` | operation |
| 30–29 | `acc` | accumulator 0–3 |
| 28–20 | `dst` | destination in data RAM; 480–511 are the bus outputs |
| 19–10 | `a` | data address; 992–1023 are the bus inputs |
| 9–0 | `b` | coefficient address |

| Operations | Status |
|---|---|
| `LDA ADDA SUBA`: load, add or subtract data | working |
| `MUL MAC MSUB MAC2`: coefficient in 2.34; `MAC2` doubles the product | working (`MSUB` not tested) |
| `MULG MACG`: coefficient in 8.28 | working |
| `RSB2`: 2 × accumulator − data, the SVF state update | working |
| `MINA MAXA`: stores the smaller or larger of accumulator and data; the accumulator is unchanged | working |
| `REP`: repeat a block, stepping addresses; `HALT` | working |
| `LOG2 EXP2 RECIP NOISE`, shifts, select, data × data, `ABS` | still to add |

- In a `REP` block, addresses step on each pass, except data addresses 0–15 (temporaries) and the bus buffers. `REP` must be followed by three `NOP`s.
- There are no hardware interlocks. A stored value can be read 14 instructions later; the compiler must schedule for this.
- One spare opcode is left, so the operations still to add need a wider opcode or a sub-code in the unused fields.
- Fault handling for programs that overrun is not built yet.

### 5.4 Standard filter

For input `x`, states `s1`, `s2`, with `g = tan(πf/fs)` and `k` = damping:

```
a1 = 1/(1 + g(g + k))    a2 = g·a1    a3 = g·a2      (calculated by the app or STM32)
v3 = x − s2
v1 = a1·s1 + a2·v3
v2 = s2 + a2·s1 + a3·v3
s1 = 2·v1 − s1           s2 = 2·v2 − s2
y  = m0·x + m1·v1 + m2·v2
```

This one structure gives low-pass, high-pass, band-pass, notch, all-pass, peak and shelf, depending on `m0`–`m2`.

**Capacity.** Measured with the prototype instruction set (`sim/tile_test.py`), a peak filter takes 10 instructions. That allows **204 filters per tile** from 2,048 cycles, if enough independent channels are interleaved to hide the 14-cycle pipeline delay.

A chain of filters on one channel must wait for each result. It takes 43 cycles per filter, so one long chain is limited to **47 filters per tile**. The compiler should always interleave channels.

## 6. Audio fabric

### 6.1 Frame bus

All blocks exchange audio through one time-shared 36-bit bus with **512 slots per frame**. A slot has one source and any number of listeners. 512 slots still fit at 192 kHz, where a frame is 512 cycles.

**Each tile adds two samples of delay** (one to process, one to cross the bus; confirmed in simulation). Input to output through one tile is three samples, about 63 µs at 48 kHz, plus the serial ports and converters. This rule affects the compiler most:

- Within a tile, blocks add no delay.
- A design split across tiles gains two samples per crossing.
- The compiler must add matching delay to parallel paths before they are mixed, for example the bands of a crossover. The app shows total latency per output.
- Feedback loops that cross tiles are allowed only through an explicit delay block.

### 6.2 Serial ports

- Four ports, each with BCLK, LRCLK and 4 data lines. Each data line can be an input or an output.
- I2S, left-justified and TDM4/8/16, with 16-, 24- or 32-bit slots.
- Each port can be clock master or slave. A slave port must be locked to the board's audio clock, or the converter in §6.3 must be used.
- BCLK is limited to 24.576 MHz, so TDM16 works at 48 kHz, TDM8 at 96 kHz and TDM4 at 192 kHz (32-bit slots).

### 6.3 Clocks and sample rate conversion

- Two low-jitter oscillators, 22.5792 and 24.576 MHz, as proposed for the Streamer.
- The selected oscillator feeds the MCLK pins **directly through a fan-out buffer**. FPGA PLL output is only used for the DSP core, because its jitter would degrade the converters.
- The STM32 has its own clock. It mutes the outputs, switches oscillator and restarts the audio.
- The recommended system has this board as clock master, with the Streamer as slave (its notes already support this).
- S/PDIF input goes through an external receiver with a built-in sample rate converter. S/PDIF output comes straight from the FPGA.
- An on-chip converter is a later research item. The ADAU1452 benchmark is 139 dB dynamic range and −120 dB THD+N [V]. Check patents first.

### 6.4 FIR and convolution

**Stage A, direct FIR.** Four 36×36 MACs on the 85F or two on the 45F, giving 8,192 or 4,096 taps per 48 kHz sample, shared between channels. No added block latency. There is no second coefficient bank, so changing an FIR while it runs needs a brief fade.

**Stage B, long convolution (later).** FFT-based, using SDRAM. Target [T]: 2 channels × 65,536 taps at 48 kHz on the 85F. With 2,048-sample blocks, the Stage A engine covers the first 4,096 taps of each channel, so there is no block latency. That uses the whole Stage A engine. Estimated SDRAM traffic is about 50 MB/s out of a peak of 197 MB/s. The spare multipliers and block RAM look sufficient, but this is unproven.

### 6.5 Delay engine

32 MB of 16-bit SDRAM at the core clock. Each 36-bit sample is stored in three 16-bit words. Target [T]: 64 delay taps at 48 kHz, using small bursts per tap. Short delays stay in tile RAM.

### 6.6 Meters and probes

Each frame-bus slot can have peak and RMS metering. Two probe channels can stream any slot to the STM32, for the app's scope and spectrum views.

## 7. FPGA resource budget [E]

| Block | 85F: mult. | 85F: block RAM | 45F: mult. | 45F: block RAM |
|---|---|---|---|---|
| Tiles (16 / 8) | 64 | 128 | 32 | 64 |
| Direct FIR | 16 | 32 | 8 | 16 |
| Frame bus, ports, routing | 0 | 8 | 0 | 8 |
| Delay engine, SDRAM | 0 | 8 | 0 | 6 |
| Meters, probes, control | 4 | 6 | 4 | 6 |
| **Used** | **84** | **182** | **44** | **100** |
| **Available [V]** | 156 | 208 | 72 | 108 |
| **Free** | 72 | 26 | 28 | 8 |

Block RAM runs out before multipliers. The 45F budget is tight at 93 %, so prototype on the 85F. Stage B convolution must fit in the free 26 block RAMs or reduce the tile count.

## 8. Changing parameters without clicks

| Change | Method |
|---|---|
| Volume, mix level | Ramp to the new value in the FPGA, set per parameter |
| Filter adjustment | Write the complete new set to the spare coefficient bank, then switch at a frame boundary |
| Rapid filter sweeps | Send small steps at about 1 kHz. Check for audible steps in the simulator |
| New preset, same design | Write the whole spare bank, then switch all tiles on the same frame |
| New design | If enough tiles are free: load it alongside, then crossfade. Otherwise: fade out, load, fade in |

After a bank switch, the host writes the same values to the other bank, so both stay equal.

## 9. STM32G0B1 controller

**Part:** STM32G0B1CET6 (LQFP-48, 7 × 7 mm, 512 KB flash, 144 KB RAM). The CBT6 has the same pinout with 128 KB flash.

### 9.1 Pins

See [Schematic-Design.md](Schematic-Design.md) §8. It replaces the provisional list that was here, which had the FPGA's INITN on PD0. That pin can have a pull-down at reset and could have stopped the FPGA from loading.

### 9.2 Firmware rules

- Built with CMake and GCC. No CubeMX or CubeIDE project needed.
- TinyUSB (MIT), which supports the G0 series [V]. Do not use ST's own USB library.
- ST-specific code sits behind one thin hardware layer.
- USB uses a vendor interface with WinUSB descriptors, so Windows needs no driver install. A second serial interface carries logs.

### 9.3 Recovery

- The ROM bootloader works over USB on PA11/PA12 [V].
- **The BOOT0 pin only works if the boot-selector option bit is set** [V]. First-time programming must set it, or the recovery button will do nothing. An empty chip starts the bootloader by itself.
- The STM32 can reload the FPGA through JTAG even if the FPGA's flash is corrupt.
- Header access to both SWD and JTAG. The STM32's JTAG pins stay high-impedance when not in use.

## 10. Start-up and storage

One 16 MB SPI flash, attached to the FPGA:

| Offset | Size | Content |
|---|---|---|
| 0x000000 | 2 MB | Recovery FPGA image, write-protected |
| 0x200000 | 2 MB | Normal FPGA image |
| 0x400000 | 1 MB | Settings, two copies |
| 0x500000 | 11 MB | Projects and presets, two copies of each header with CRC |

**Images must be compressed** (`ecppack --compress`). Compressed, an 18-tile 85F image is about 1.4 MB and a 12-tile 45F image is 0.9 MB. A 16-tile image is 2.23 MB uncompressed, which does not fit the slot. FIR, delay and port logic will add to this, so check it again when they exist. The ECP5 supports falling back to a golden image [V], and Trellis includes `ecpmulti` to build such images [V].

1. Power rails come up and the FPGA configures itself, with outputs muted.
2. The FPGA checks and loads the default project, then unmutes. A bad CRC keeps it muted.
3. The STM32 sets up any external converters over I2C. Boards whose converters need this stay muted until the STM32 reports ready, or a 2 s timeout passes.
4. If the STM32 later stops responding, audio carries on with the last settings.

The STM32 normally writes the flash through the FPGA. Only a valid, fully written image is marked usable.

## 11. Control protocol

Specified in **[Interface-Spec.md](Interface-Spec.md)** and implemented in `hdl/control.sv` and `software/TileDsp`.

- The FPGA understands the protocol directly, so a development board can be programmed through its USB serial chip with no STM32.
- On the OHDSP board the STM32 passes frames through unchanged and answers its own message types. **The STM32–FPGA link is therefore a UART, not SPI**.
- Still to add: stored projects, parameter ramps, port and clock settings, probe streams, firmware update, and a lock for when two hosts are connected.
- Use a USB ID from pid.codes, or similar. Do not borrow another vendor's.

## 12. Windows software

| Layer | Job |
|---|---|
| Project file | Plain text, stable ordering, works with git |
| Compiler | Checks the graph, splits it across tiles, matches latency, allocates memory, schedules instructions |
| Simulator | Runs the compiled program bit-exactly on WAV files or live audio |
| Command line | Build, simulate, load and test without the GUI |
| GUI | Signal-chain view, node graph, filter plots, live tuning, meters, measurement import |

**Languages (decided 2026-12-22):**

| Part | Language |
|---|---|
| Compiler, simulator, command line, GUI | **C#** on .NET 10, with Avalonia for the GUI |
| Parallel version of the simulator, then the compiler if it is still useful | **Rust** |
| Golden reference for the tile | Python |
| STM32 firmware | C |
| FPGA | SystemVerilog, limited to what Yosys supports |

**How the Rust version works.** It starts alongside the C# one, partly as a way to learn Rust, so it must never hold the project up:

- C# is the version that ships. Rust follows one small piece at a time, in the order below.
- Both read the same project files and must pass the same bit-exact test vectors, generated by the Python model. A disagreement shows a bug in one of them.
- Order: (1) fixed-point round and saturate, (2) one filter, (3) the tile instruction set, (4) a whole multi-tile design, (5) the compiler.
- Decision point after step 4: compare speed. If C# cannot simulate large designs in real time and Rust can, the app calls the Rust simulator as a library. Otherwise Rust stays a learning project.

Projects are JSON files with comments allowed; see `software/examples/two-way-stereo.json`.

**First block library:** gain, mute, mix, phase invert, delay, parametric EQ, crossover (Butterworth, Linkwitz-Riley), FIR, compressor, limiter, noise gate, tone/noise generator, meter.

Each block consists of a description, its tile code, a coefficient calculator and tests, so others can contribute them.

## 13. Development plan

| Stage | Work | Gate to pass before moving on |
|---|---|---|
| 0 | Install OSS CAD Suite; build one MAC, then one tile, then 16 | **G1 (passed, §18):** 16 tiles place and route on the 85F at ≥ 98.304 MHz, with 10 % margin |
| 1 | Python reference model and assembler; one tile in HDL | **G2:** HDL output matches the model bit for bit over 1 million samples |
| 2 | OHDSP board, revision A: small, four layers (§14), with I2S converters. A ULX3S is an optional alternative | **G3:** stereo EQ runs for 24 h without a fault; measured noise matches the converter's limit |
| 3 | Compiler, simulator, command line; Nucleo-G0B1RE as controller | **G4:** a 2-in, 8-out crossover builds from a text file and can be tuned live |
| 4 | OHDSP board, revision B: the full feature set | **G5:** passes the bring-up tests; both FPGA sizes fit |
| 5 | GUI, dynamics, presets | |
| 6 | Long convolution; on-chip sample rate converter research | |

If G1 fails, the first options are fewer tiles, a deeper pipeline, or a faster speed grade. See the note below before ordering a PCB.

**Ordering revision A before G3 (changed 2026-12-23).** Earlier drafts said not to start a PCB before G3. Revision A is now the board that G3 is tested on, so the pre-order checklist in [Schematic-Design.md](Schematic-Design.md) §13 takes its place. The cost of this choice: if revision A does not start, there is no known-good board to compare it with. Do not order revision B before G3.

## 14. Board outline

The table shows the full feature set, planned for revision B. **Revision A leaves out S/PDIF, analogue inputs, encoder, IR and the display header.**

| Item | Proposal |
|---|---|
| Size | 100 × 100 mm, V1/V2 style |
| FPGA | LFE5U-85F in caBGA-381 (17 × 17 mm, 0.8 mm pitch, 205 I/O); 45F option (203 I/O). Use only pins common to both |
| Audio headers | 4 × V2 I2S 2×8 and 4 × V1-style I2S 2×5, with 0 Ω clock links, 33 Ω source resistors and separately buffered resets |
| Control headers | 1 × SPI 2×6 (host in), 1 × I2C 2×4, V2 pinouts |
| S/PDIF | Optical and coaxial, in and out |
| Memory | 32 MB 3.3 V x16 SDRAM; 16 MB SPI flash |
| USB | USB-C, device only |
| Other | 6 protected analogue inputs, encoder, IR, display header, SWD, JTAG |

| Rail | For | First sizing [E] |
|---|---|---|
| 1.1 V | FPGA core. Static current is 212 mA typical for the 85F [V]; dynamic is unknown | 3 A |
| 2.5 V | FPGA auxiliary supply (2.375–2.625 V [V]) | 0.5 A |
| 3.3 V | I/O, STM32, memory | 2 A |
| 3.3 V clean | Oscillators and clock buffer | separate low-noise regulator |

- Power-on reset waits for the 1.1 V, 2.5 V and bank 8 I/O supplies [V]. Rails must rise monotonically [V].
- **The 3.3 V rail must come up before 1.1 V or 2.5 V**, because the FPGA loads from flash as soon as those are good [V].
- Circuits, part numbers and power-up order are in [Schematic-Design.md](Schematic-Design.md) §4.
- Estimate core current properly from the G1 build before choosing the regulator.
- Revision A aims for four layers. A trial layout of the FPGA, SDRAM and 1.1 V supply must confirm it; six layers is the fallback.

FPGA I/O on revision A: 108 of 203 used. The pin plan is [FPGA-Pins-RevA.csv](FPGA-Pins-RevA.csv), checked with the tools on both FPGAs.

## 15. Sources

| Fact | Source |
|---|---|
| ECP5 multipliers, RAM, packages, I/O counts | Lattice ECP5 product page, read 2026-12-22 |
| ECP5 speeds, supplies, static current, dual boot | FPGA-DS-02012 v1.9 (2018). Supplies, reset and pin rules rechecked in v3.4 (2025); multiplier speeds are still from v1.9 |
| Tool support for `MULT18X18D` and `ALU54B` | nextpnr `ecp5/pack.cc` and Yosys `lattice/dsp_map_18x18.v`. Project Trellis's README is more cautious about advanced DSP features |
| STM32G0B1 | ST DS13560 Rev 6 |
| ADAU1452 | Analog Devices data sheet Rev. A (2014) |
| Filter precision | `sim/filter_precision.py` |

## 16. Risks

| Risk | Effect | Action |
|---|---|---|
| Later features (FIR, SDRAM, ports) slow the clock | Fewer filters | Rerun §18 after each one; keep the floorplan |
| nextpnr sometimes hangs or fails to finish routing | Builds need watching | Time limit, watchdog and several seeds |
| Revision A does not start, with no known-good board to compare | Slow fault-finding | Supply links, test points, JTAG and serial headers; compare the circuits with the open ULX3S design; fit one or two boards first |
| Four layers are not enough | Redesign for six | Trial layout before ordering |
| Block RAM runs short | Fewer tiles or taps | Track it from the first full build |
| Compiler cannot split designs well | Unused capacity | Start with one tile, then manual placement, then automatic |
| Bus latency confuses users | Combing or crossover errors | Automatic latency matching; show latency in the app |
| Long filter chains add noise | Worse than predicted | Extend the precision test; add 4 state bits |
| SDRAM traffic couples into audio clocks | Higher noise | Keep the clock tree separate; measure at G3 |

## 17. Open questions

1. **Licences.** V2 PCBs are CERN-OHL-S v2 (repository README). Suggested for the rest: CERN-OHL-S for the HDL, GPLv3 for the app, and a permissive licence for blocks, as they end up inside users' projects.
2. **Name.** Needs a trademark check.
3. **S/PDIF receiver with sample rate converter.** Choose a part that is in production. The SRC4392 is a candidate; availability not checked.
4. **I2S header.** The Streamer's open question about V1 2×5 cable compatibility affects this board too.
5. **Clock direction.** The Streamer and this board can both drive MCLK. Agree the default 0 Ω links so only one does.

## 18. Results so far

### Place and route (gate G1)

Speed grade 6, host link and meters included, FIR, delay and audio ports not included. The core clock needs 98.304 MHz.

| Tiles | FPGA | Floorplan | Seed | Speed | Margin | Block RAM |
|---|---|---|---|---|---|---|
| 12 | 45F | yes | 1 | **109.3 MHz** | 11 % | 94 % |
| 12 | 45F | yes | 2 | routing did not finish | | |
| 12 | 45F | no | 2 | 88.9 MHz | too slow | 94 % |
| 16 | 85F | yes | 1 | 105.6 MHz | 7 % | 64 % |
| 16 | 85F | yes | 2 | 105.2 MHz | 7 % | 64 % |
| 16 | 85F | no | 1 | 105.9 MHz | 8 % | 64 % |
| 18 | 85F | yes | 1 | **108.5 MHz** | 10 % | 72 % |
| 18 | 85F | yes | 2 | 105.2 MHz | 7 % | 72 % |
| 18 | 85F | no | 1 | routing did not finish; 103.2 MHz on slightly older code | 5 % | 72 % |

- **The best builds use the floorplan:** 18 tiles on the 85F (two more than planned) and 12 on the 45F, both with at least 10 % margin.
- At 16 tiles on the 85F the floorplan makes no real difference. It matters on fuller designs.
- 16 tiles alone reached 8 % margin, not 10 %. G1 counts as passed because 18 tiles reached 10 %.
- 12 tiles on the 45F leave only 6 block RAMs, so there is no room for FIR or delay. The 8-tile budget in §7 still stands for a full design.
- Results vary by up to about 5 MHz between seeds, and some seeds never finish. Route several and keep the fastest.
- With the floorplan, the slowest path is the one-clock 80-bit accumulator loop inside a tile, not wiring between blocks.
- 20 and 24 tiles were tried only on early code and did not pass. 24 tiles used 93 % of the block RAM.

These are the tools' estimates for the worst case. Nothing has run on hardware.

### What made the difference

| Problem | Fix |
|---|---|
| Yosys merged identical registers of different tiles into one shared copy | `keep_hierarchy` on the tile, joined up after synthesis (see `build.py`) |
| Host link chose reply bytes and updated the checksum in one clock | Replies buffered in a shift register; checksum one bit per clock |
| Frame, run and bank signals went straight into logic in every tile | A registered copy in each tile |
| Logic after the coefficient RAM, for a read/write clash that cannot happen | `no_rw_check` on coefficient and program memory |
| Tile parts spread across the chip | `hdl/floorplan.py` |

### Floorplan

The script picks the layout for the FPGA.

**85F:** eighteen equal areas, six across and three down, each with one row of multipliers and one row of block RAM. The middle strip holds the host link, meters and frame bus. One row of 52 block RAMs is left free for FIR and delay.

**45F:** twelve areas, four across and three down, with the same middle strip.

### Building

```sh
python build.py --board timing --device 85 --tiles 18    # the DSP alone, as in the table above
python build.py --device 85 --tiles 16                   # complete image for a ULX3S board
```

- The script does synthesis, placement, routing and packing, and keeps the first seed with enough margin or the fastest one.
- nextpnr sometimes hangs, or loops on the last few connections. The script notices, stops that run and tries another seed.
- nextpnr's own log says FAIL below 110 MHz. That is a deliberately strict target; the design needs 98.304 MHz.
- `--router router2` finished every time, but gave much slower results.

### Simulation

| Test | Result |
|---|---|
| One tile against the Python model | 21,000 outputs, 0 mismatches (G2 asks for 1 million) |
| Host protocol | 22 checks pass |
| ULX3S design, through its pins only | Serial link, all 8 audio channels bit for bit, lights, headphone jack |
| C# tool with the simulated FPGA (2 tiles) | Audio after loading and after tuning matches bit for bit, 2,400 values each |

### Development board (towards gate G3)

`hdl/boards/ulx3s.sv` puts the DSP on a Radiona ULX3S, with the clock, serial link, four stereo I2S inputs and outputs, and a basic feed to the headphone jack. See [Getting-Started-ULX3S.md](Getting-Started-ULX3S.md). It has not run on a board yet.

| Build | Speed (98.333 MHz needed) | Margin | Image |
|---|---|---|---|
| ULX3S-85F, 16 tiles | 103.8 MHz | 6 % | 1.24 MB |
| ULX3S-45F, 12 tiles | 109.5 MHz | 11 % | 0.90 MB |
