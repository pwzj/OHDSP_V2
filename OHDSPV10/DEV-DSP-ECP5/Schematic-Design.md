# Tile DSP board, revision A – schematic design guide

Everything needed to draw the schematic. The reasons behind the architecture are in [Design-Notes.md](Design-Notes.md); connector pinouts are in [CONNECTORS.md](CONNECTORS.md).

Status 2026-12-22: ready to start drawing. No schematic exists yet, and the design has not run on any hardware. **Design-Notes.md §13 says not to order a PCB before the design has run on a development board (gate G3).** Drawing the schematic now is fine.

How sure each item is:

- **[D]** from the maker's data sheet or note (listed in §14)
- **[T]** checked with the FPGA tools
- **[S]** copied from the Streamer or V1 boards
- **[E]** our estimate or choice: review it

## 1. Rules that are easy to miss

1. **The 3.3 V supply must be up before the 1.1 V or 2.5 V supply.** The FPGA loads itself from flash as soon as its core and auxiliary supplies are good, so the flash must be working by then [D]. A supervisor chip does this (§4).
2. **Signals that leave the board go to FPGA banks 0 and 1 only.** The left and right banks can be overloaded or damaged if another powered board drives them while this one is off [D]. The pin plan already does this.
3. **Audio clocks to the converters never pass through the FPGA.** They go from oscillator to buffer to header.
4. **`AUD_MUTE` needs a 2.2 kΩ pull-up, not 10 kΩ.** While loading, the FPGA pulls its pins down with up to 150 µA [D]. With 10 kΩ, that could leave the line at only 1.8 V.
5. **Do not connect the FPGA balls marked RESERVED to anything** [D].
6. **Never put a needed pull-up signal on STM32 pins PA8, PB15, PD0 or PD2.** They can have a pull-down at reset [D]. An earlier pin list had the FPGA's INITN on PD0, which could have stopped the FPGA from loading. §8 fixes this.
7. **Set the STM32's boot-selector option bit at first programming**, or the BOOT0 button does nothing [D].

## 2. Sheets

Follow the V10 template: page N uses references N00–N99.

| Page | Sheet | Refs | Content |
|---|---|---|---|
| 1 | root | – | sheet symbols |
| 2 | `Power_Input` | 2xx | DC input, protection, 5 V buck, 5 V select |
| 3 | `Power_Rails` | 3xx | 3.3 V, 1.1 V, 2.5 V, 1.8 V, clean 3.3 V, supervisor |
| 4 | `FPGA_Power_Config` | 4xx | supply balls, decoupling, flash, straps, JTAG |
| 5 | `FPGA_IO` | 5xx | all FPGA I/O to net labels |
| 6 | `SDRAM` | 6xx | 32 MB SDRAM |
| 7 | `Controller` | 7xx | STM32G0B1, USB-C, SWD, debug UART |
| 8 | `Clocks` | 8xx | oscillators, buffers |
| 9 | `I2S_Headers` | 9xx | four 2×8 headers |
| 10 | `SPDIF` | 10xx | receiver with rate converter, inputs, outputs |
| 11 | `Control` | 11xx | SPI host, I2C, display, analogue, encoder, IR, expansion, LEDs |

## 3. Main parts

| Function | Part | KiCad symbol / footprint | Notes |
|---|---|---|---|
| FPGA | LFE5U-85F-6BG381C, or 45F | `FPGA_Lattice:LFE5U-85F-6BG381x` / `Package_BGA:Lattice_caBGA-381_17x17mm_Layout20x20_P0.8mm` | The symbol's I/O balls match the tool's database [T]. No 45F symbol was found in KiCad: use the 85F one and leave K16 and K17 unconnected |
| Controller | STM32G0B1CET6 | `MCU_ST_STM32G0:STM32G0B1CETx` / `LQFP-48_7x7mm_P0.5mm` | **Not** the part ending in N, which has different pins |
| Flash | W25Q128JVSIQ, 16 MB | `Memory_Flash:W25Q128JVS` / `SOIC-8_5.3x5.3mm_P1.27mm` | |
| SDRAM | 16M × 16, 3.3 V, TSOP-54, 166 MHz grade | `Memory_RAM:MT48LC16M16A2TG` (standard pinout) / `TSOP-II-54_22.2x10.16mm_P0.8mm` | Candidates: AS4C16M16SA-6TCN, IS42S16160J-6TLI. LCSC marks W9825G6KH-6 "not recommended for new designs" |
| Bucks ×3 | ST1S40IPUR | `OHDSP_IC_Power:ST1S40IPUR` | Already in our library and on the Streamer |
| 2.5 V, 1.8 V LDO | TLV75725PDBV, TLV75718PDBV | `Regulator_Linear` / SOT-23-5 | |
| Clean 3.3 V LDO | LP5907MFX-3.3 | `Regulator_Linear` / SOT-23-5 | 5.5 V maximum input [D] |
| Supervisor | TPS3839 with a 2.63 V or 2.93 V threshold | `Power_Supervisor:TPS3839DBZ` / SOT-23 | **Confirm the exact part number and output type** |
| S/PDIF + rate converter | SRC4392IPFBR | `Audio:SRC4392xPFB` / `TQFP-48_7x7mm_P0.5mm` | About $17 each. RS lists the tray version (no R) as discontinued; check before committing |
| Clock buffers ×2 | NB3L553 | `OHDSP_V1_Symbols:IC-CLK-FANOUT-NB3L553` | As V1 and Streamer |
| Oscillators | 22.5792 and 24.576 MHz, 3.3 V CMOS | `OHDSP_V1_Symbols:XTAL-OSC-4PIN` | **Must have a true tri-state output enable.** Part not chosen; also open on the Streamer |
| USB-C | GCT USB4110 | footprint in `OHDSP-Electromech` | As Streamer |
| USB ESD | USBLC6-2SC6 | `OHDSP_Discretes` | |

**Libraries.** The template only accepts parts from `kicad-libs-v10`. Copy these in first: FPGA, STM32, flash, SDRAM, SRC4392, TLV757, LP5907 and TPS3839, with their footprints.

## 4. Power

```
7–18 V DC ─► PTC, diode ─► buck ─► 5 V select ─► +5V ─┬─► buck ─► +3V3 ─┬─► supervisor ─► enables +1V1 and +2V5
                      5 V DC (V1 PSU) ───┘            │                  ├─► LDO ─► +2V5 (FPGA auxiliary)
                                                      ├─► buck ─► +1V1   └─► LDO ─► +1V8 (SRC4392 core)
                                                      └─► LDO ─► +3.3VA (oscillators, clock buffers)
```

USB does not power the board. All these rail names already exist in `OHDSP_PWR_V10`.

### Loads

| Rail | Limits | First sizing [E] | Source |
|---|---|---|---|
| +5V | | 2.2 A | ST1S40, 3 A |
| +3V3 | 3.135–3.465 V (S/PDIF chip: 3.0–3.6 V) | 1 A | ST1S40, 3 A |
| +1V1 | **1.045–1.155 V** [D] | 2 A | ST1S40, 3 A |
| +2V5 | 2.375–2.625 V [D] | 0.2 A | TLV75725, 1 A |
| +1V8 | 1.65–1.95 V [D] | 0.1 A | TLV75718, 1 A |
| +3.3VA | 3.0–3.6 V | 0.1 A | LP5907, 250 mA |

The FPGA core draws 212 mA before doing any work (85F, typical) [D]. **The working current is unknown.** Measure it on the ULX3S, or estimate it with Lattice's power calculator, before laying out the PCB.

### Buck circuits

All three use the Streamer's circuit: 3.3 µH WE-LQS 5040, 2 × 10 µF + 100 nF in, 2 × 47 µF out, 100 pF feed-forward not fitted [S]. The feedback voltage is 0.8 V [D].

| Rail | Top resistor | Bottom resistor | Result | Enable |
|---|---|---|---|---|
| 5 V | 110 k | 20 k | 5.2 V [S] | VIN |
| +3V3 | 36 k | 11.5 k | 3.30 V [S] | +5V |
| +1V1 | **7.5 k, 0.1 %** | **20 k, 0.1 %** | 1.100 V | `PWR_OK` |

- The ST1S40's reference is ±3 % over temperature [D] and the FPGA allows ±5 %. Use 0.1 % resistors on +1V1 to keep the rest for ripple.
- Check the +1V1 output for stability: the Streamer never ran this part at 1.1 V. ST's own example is 1.2 V with 1.5 µH and 47 µF [D].

### Power-up order

1. +5V, then +3V3, come up. The flash, STM32 and all FPGA I/O banks are now powered.
2. The supervisor waits until +3V3 passes its threshold, then about 200 ms more [D], and releases `PWR_OK`.
3. `PWR_OK` enables +1V1 and +2V5. Put 100 kΩ from `PWR_OK` to GND, so both stay off before the supervisor works.
4. The FPGA loads from flash.

`PWR_OK` also drops if +3V3 sags, which restarts the FPGA cleanly.

| Check | Limit [D] | This design |
|---|---|---|
| Ramp speed, all supplies | 0.01–10 V/ms, rising steadily | Bucks: about 1 ms soft start, so 3.3 V/ms at most on the FPGA rails. TLV757: 550 µs typical, 4.5 V/ms |
| +3V3 against flash | above the flash's input-high level first | supervisor threshold is above 2.31 V (0.7 × 3.3 V) |

## 5. FPGA supplies, straps and flash (`FPGA_Power_Config`)

### Supply balls

Take the ball numbers from the KiCad symbol.

| Supply | Balls | Connect to |
|---|---|---|
| VCC | 20 | +1V1, as a plane |
| VCCAUX | F6, F15, P6, P15 | +2V5 |
| VCCIO0, 1, 2, 3, 6, 7, 8 | 18 in total | +3V3, all banks |
| RESERVED | W4, W5, W8, W9, W10, W11, W13, W14, W17, W18 | **nothing** (no-connect flags) |

Lattice's checklist asks for "proper decoupling" but gives no values. Starting point [E]:

| Rail | At the balls | Nearby |
|---|---|---|
| +1V1 | 10 × 100 nF, 4 × 1 µF | 2 × 22 µF |
| +2V5 | 4 × 100 nF, 1 × 1 µF | 10 µF |
| +3V3, each bank | 2 × 100 nF, 1 × 1 µF | 2 × 22 µF shared |

### Straps and configuration pins

| Pin | Ball | Connect |
|---|---|---|
| CFG_2 | R4 | GND |
| CFG_1 | T4 | 4.7 kΩ to +3V3 |
| CFG_0 | U4 | GND |
| PROGRAMN | W3 | 4.7 kΩ to +3V3; STM32 PC14 (open-drain); test point |
| INITN | V3 | 4.7 kΩ to +3V3; STM32 PC15 (open-drain); test point |
| DONE | Y3 | 4.7 kΩ to +3V3 [E]; STM32 PC13; test point |
| CCLK | U3 | flash CLK through 33 Ω; 4.7 kΩ to GND |

CFG 010 selects loading from SPI flash. These values are from Lattice's TN1269 (2014) [D]. **Check them against the current FPGA-TN-02038 and FPGA-TN-02039**, which could not be read.

### Flash

| W25Q128JV pin | Signal | FPGA ball | Extra |
|---|---|---|---|
| 1 /CS | `FLASH_CSN` | R2 | 4.7 kΩ to +3V3 |
| 2 IO1 | `FLASH_MISO` | V2 | |
| 3 IO2 | `FLASH_WPN` | Y2 | 10 kΩ to +3V3 |
| 5 IO0 | `FLASH_MOSI` | W2 | |
| 6 CLK | `FLASH_CLK` | U3 (CCLK) | 33 Ω at the FPGA |
| 7 IO3 | `FLASH_HOLDN` | W1 | 10 kΩ to +3V3 |

After loading, the design reaches the flash clock only through the FPGA's `USRMCLK` block. That needs `MASTER_SPI_PORT=DISABLE`, which `reva.lpf` sets [T].

### JTAG

Shared by the STM32 and a header. The STM32 keeps its pins high-impedance when not using them.

| Signal | Ball | Pull [D] | STM32 |
|---|---|---|---|
| TCK | T5 | 4.7 kΩ to GND | PD1 |
| TMS | U5 | 4.7 kΩ to +3V3 | PF0 |
| TDI | R5 | 4.7 kΩ to +3V3 | PF1 |
| TDO | V4 | 4.7 kΩ to +3V3 | PB11 |

## 6. FPGA I/O (`FPGA_IO`)

The full list is in **[FPGA-Pins-RevA.csv](FPGA-Pins-RevA.csv)**: 103 signals with ball, bank, direction and drive strength. The matching tool constraints are in `hdl/boards/reva.lpf`.

| Bank | Side | Used / available | Signals |
|---|---|---|---|
| 0 | top | 18 / 27 | I2S 1 and 2, SPI host, mute, external clock |
| 1 | top | 22 / 33 | I2S 3 and 4, S/PDIF out, expansion |
| 2 | right | 21 / 32 | SDRAM clock, address, control |
| 3 | right | 18 / 33 | SDRAM data |
| 6 | left | 9 / 33 | audio clock, STM32 |
| 7 | left | 10 / 32 | S/PDIF receiver, LEDs |
| 8 | bottom | 5 / 13 | flash |

**Checked with the tools [T]:** a test design using every pin routes and packs on both the 85F and 45F, and all four I2S bit clocks can be used as real clocks.

**Moving pins.** Do it freely to make the PCB easier, but:

- stay within the same bank;
- keep `mclk` and the four `bclk` signals on PCLKT pins (H2, G2, F2, G3, B11, A10, B12, D11, J19, J20, L19, L20);
- edit `hdl/boards/reva_pins.py`, not the CSV or LPF, then run `python hdl/boards/reva_pins.py --check`.

Unused I/O: no-connect flags. The FPGA pulls them down by itself [D].

## 7. SDRAM

- All 39 signals are in the CSV. Tie VDD and VDDQ to +3V3, with 100 nF per supply pin pair and 2 × 10 µF.
- 33 Ω in series on `SDRAM_CLK` at the FPGA. Footprints for 0–33 Ω packs on the data lines are optional [E].
- 10 kΩ pull-down on `SDRAM_CKE`, so the memory stays idle while the FPGA loads [E].
- Pin 40 is not connected.
- **No SDRAM controller has been written.** Pins and part are chosen, but nothing has tested them.

## 8. Controller (`Controller`)

This table replaces the provisional list in earlier versions of Design-Notes.md. The alternate functions match KiCad's STM32 pin data. Confirm them once in ST's CubeMX.

| Pin | Port | Signal | Notes |
|---|---|---|---|
| 1 | PC13 | `FPGA_DONE` | input |
| 2 | PC14 | `FPGA_PROGRAMN` | open-drain; PC13–15 can sink 3 mA only [D] |
| 3 | PC15 | `FPGA_INITN` | open-drain or input |
| 4 | VBAT | +3V3 | 100 nF |
| 5 | VREF+ | +3V3 through a ferrite | 1 µF + 100 nF |
| 6 | VDD | +3V3 | 4.7 µF + 100 nF |
| 7 | VSS | GND | |
| 8 | PF0 | `JTAG_TMS` | |
| 9 | PF1 | `JTAG_TDI` | |
| 10 | PF2 | NRST | 100 nF, reset button |
| 11–14 | PA0–PA3 | `AUX1`–`AUX4` | ADC inputs 0–3 |
| 15 | PA4 | `USB_VBUS_SENSE` | 56 k / 100 k from VBUS [S] |
| 16 | PA5 | `MCU_SCK` | spare fast link to the FPGA (SPI1) |
| 17 | PA6 | `MCU_MISO` | |
| 18 | PA7 | `MCU_MOSI` | |
| 19, 20 | PB0, PB1 | `AUX5`, `AUX6` | ADC inputs 8, 9 |
| 21 | PB2 | `MCLK_SEL` | 10 kΩ to GND |
| 22 | PB10 | `IR_IN` | TIM2 channel 3 |
| 23 | PB11 | `JTAG_TDO` | input |
| 24 | PB12 | `DISP_CS` | SPI2 |
| 25 | PB13 | `DISP_SCK` | |
| 26 | PB14 | `DISP_MISO` | |
| 27 | PB15 | `DISP_MOSI` | |
| 28 | PA8 | `LED_STATUS` | |
| 29 | PA9 | `MCU_TX` | USART1, 2 Mbaud, to FPGA `mcu_rx` |
| 30 | PC6 | `MCU_IRQ` | from FPGA |
| 31 | PC7 | `MCU_MUTE_REQ` | to FPGA, high = mute |
| 32 | PA10 | `MCU_RX` | from FPGA `mcu_tx` |
| 33, 34 | PA11, PA12 | USB D−, D+ | through the USBLC6 |
| 35 | PA13 | SWDIO | |
| 36 | PA14 | SWCLK and BOOT0 | button to +3V3 through 1 kΩ |
| 37 | PA15 | `MCU_CSN` | spare fast link |
| 38 | PD0 | `DISP_DC` | |
| 39 | PD1 | `JTAG_TCK` | |
| 40 | PD2 | `LED_USER` | |
| 41 | PD3 | `CONV_RSTN` | open-drain, 10 kΩ to +3V3 |
| 42 | PB3 | `ENC_SW` | |
| 43, 44 | PB4, PB5 | `ENC_A`, `ENC_B` | TIM3 encoder mode |
| 45, 46 | PB6, PB7 | `I2C_SCL`, `I2C_SDA` | 2.2 kΩ to +3V3 |
| 47, 48 | PB8, PB9 | `DBG_TX`, `DBG_RX` | USART3 |

- **Every pin is used.** Anything extra must replace a signal; the spare fast link (4 pins) is the first to give up.
- No crystal: the STM32 trims its clock from USB. Audio does not depend on it.
- USB-C: 5.1 kΩ from each CC pin to GND.
- **The FPGA alone drives `AUD_MUTE`.** The STM32 can only ask for mute, so a crashed STM32 cannot stop the audio.

## 9. Clocks

Copy the Streamer's circuit (its Design-Notes.md §4i) [S]:

- Two oscillators, enabled alternately by `MCLK_SEL` and an NC7SZU04 inverter. Low selects 22.5792 MHz.
- Each output through 33 Ω to `MCLK_MUX`, which feeds both NB3L553 buffers.
- Everything on this sheet runs from +3.3VA.

| Buffer output | Goes to |
|---|---|
| 1–4 | I2S headers 1–4, each through a fitted 0 Ω link and 33 Ω |
| 5 | FPGA `mclk`, ball G2 |
| 6 | SRC4392 MCLK, pin 25 |
| 7, 8 | test points |

- The FPGA makes its internal clock with ×4: 98.304 or 90.3168 MHz. The same settings suit both oscillators.
- **External clock option:** header 1's MCLK pin also goes to FPGA `mclk_ext` (ball A6) through a 0 Ω link that is *not* fitted. Fit it, and remove header 1's buffer link, to run the DSP from another board's clock. The other headers would then still carry this board's own clock.

## 10. I2S headers

Four V2 2×8 headers; pinout in CONNECTORS.md.

- 33 Ω in series on every clock and data line, near the FPGA. When a line is an input, the resistor belongs at the sending board.
- `CONV_RSTN` goes to pin 16 of all four headers.
- Every data line can be an input or output, set by the design.
- **This board and the Streamer can both drive MCLK.** Remove the MCLK link at one end before joining them.
- Add ESD protection if cables leave the case [E].

## 11. S/PDIF

### SRC4392

| Pins | Connect |
|---|---|
| 9 VCC | +3V3 through 2.2–10 Ω or a ferrite, 10 µF + 100 nF [D] |
| 33 VDD33, 42 VIO | +3V3, 100 nF each, 10 µF |
| 17 VDD18 | +1V8, 100 nF, 10 µF |
| 44 BGND | to pin 10 AGND, then to the ground plane [D] |
| 18 CPM | +3V3, which selects I2C [D] |
| 19 A0, 21 A1 | GND |
| 20 SCL, 22 SDA | `I2C_SCL`, `I2C_SDA` |
| 24 RST | `CONV_RSTN` |
| 25 MCLK | clock buffer output 6 |
| 13 RXCKI, 14 MUTE | GND. Use MCLK as the receiver's reference clock |
| 37 BCKA, 38 LRCKA | FPGA `src_bck`, `src_lrck` (the FPGA is master) |
| 40 SDOUTA | FPGA `src_sdo` |
| 39 SDINA | FPGA `src_sdi`, spare |
| 11 LOCK, 15 RDY | FPGA `src_lockn`, `src_rdyn` |
| 46 SDINB | GND |
| 47, 48 LRCKB, BCKB | 10 kΩ to GND |
| 23 INT | 10 kΩ to +3V3, test point |
| All others | no connection, or test points |

The chip starts up powered down with its registers at default [D], so there is **no S/PDIF input until the STM32 has set it up over I2C**.

### Inputs and outputs

| Path | Circuit |
|---|---|
| Coaxial in | 75 Ω to GND at the socket, 100 nF to RX1+; RX1− to GND through 100 nF [D] |
| Optical in | 3.3 V TOSLINK receiver to RX2+, following Figure 85 of the data sheet for RX2− |
| Coaxial out | FPGA `spdif_coax_o` → 240 Ω → output, 110 Ω to GND, 100 nF in series. About 0.5 V into 75 Ω [E] |
| Optical out | FPGA `spdif_opt_o` → 3.3 V TOSLINK transmitter |

The V1 library has `IC-SPDIF-RX-OPTO` and `IC-SPDIF-TX-OPTO`. Confirm that parts at 3.3 V are still made. An isolation transformer on the coaxial sockets is a worthwhile option.

## 12. Control and user connections

- **SPI host in, 2×6:** this board is the *slave*. FPGA `host_sck`, `host_mosi`, `host_miso`, `host_csn`, 33 Ω on MISO. RST and MUTE: bring to test points on revision A.
- **I2C, 2×4:** shared with the SRC4392. `CONV_RSTN` on RST, `AUD_MUTE` on MUTE.
- **Mute:** `AUD_MUTE` is high when muted, as on V1. 2.2 kΩ to +3V3.
- **Analogue ×6:** 1 kΩ in series, 100 nF to GND and a clamp diode pair to +3V3 and GND at each pin. 0–3.3 V, suits 10 kΩ potentiometers.
- **Encoder:** 10 kΩ pull-ups and 10 nF on each line.
- **LEDs:** 4 on the FPGA, 2 on the STM32, 1 on +3V3; 1 kΩ each.
- **Expansion:** 8 FPGA pins, 33 Ω each.

## 13. Before sending the schematic to layout

- [ ] ERC clean, and the netlist checked with the template's `verify.py`
- [ ] FPGA balls in the netlist match FPGA-Pins-RevA.csv exactly
- [ ] `python hdl/boards/reva_pins.py --check` passes
- [ ] Every RESERVED ball has a no-connect flag
- [ ] 2.2 kΩ on `AUD_MUTE`; 0.1 % resistors on +1V1
- [ ] Core current measured or estimated
- [ ] Items marked *check* or *confirm* here are closed
- [ ] Gate G3 passed before ordering boards

**Open items**

1. Lattice FPGA-TN-02038 and FPGA-TN-02039: confirm straps, DONE and flash wiring.
2. Core current of the 85F at full load.
3. Oscillator part with a tri-state output enable.
4. TPS3839 part number and output type.
5. TOSLINK parts at 3.3 V.
6. SDRAM part choice, then its data sheet against the KiCad symbol.
7. SRC4392 supply and price; decide whether to make S/PDIF input optional.
8. NB3L553 data sheet: it could not be opened. The circuit relies on the V1 and Streamer designs.
9. Boxed 2×8 header footprint. `CONN_DIL_2X8_BOX_1MM` is now in the library; check it before use.
10. FIR, delay (SDRAM), TDM and S/PDIF output logic are not written, so these pins are planned but untested.

**Layout notes:** 100 × 100 mm, six layers. SDRAM on the FPGA's right, flash below, I2S headers above, STM32 and clocks on the left. Keep the clock parts away from the bucks and the SDRAM.

## 14. Sources

| Document | Used for |
|---|---|
| Lattice FPGA-DS-02012 **v3.4**, September 2025 | supplies, power-up order, ramp limits, pin rules, currents |
| Lattice TN1269, March 2014 (old) | strap and JTAG resistors |
| Project Trellis pin database, OSS CAD Suite 2026-12-21 | FPGA balls, banks and clock pins |
| KiCad 10 libraries | FPGA supply balls, chip pin numbers |
| ST DS13560 (STM32G0B1) and ST1S40 data sheets | pins, reset behaviour, buck limits |
| TI SRC4392 (SBFS029D), TLV757P, LP5907 data sheets | S/PDIF wiring, regulators |
| Streamer `Design-Notes.md` | headers, clocks, bucks, USB |
| Distributor web pages, seen 2026-12-22 | stock, price and status. Undated and sometimes contradictory: check again |
