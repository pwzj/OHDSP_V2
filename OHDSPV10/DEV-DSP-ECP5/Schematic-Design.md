# Tile DSP board, revision A – schematic design guide

Everything needed to draw the schematic. The reasons behind the architecture are in [Design-Notes.md](Design-Notes.md); connector pinouts are in [CONNECTORS.md](CONNECTORS.md).

Status 2026-12-23: the schematic is drawn, in [../DEV-DSP-ECP5-RevA/](../DEV-DSP-ECP5-RevA/). The design has not run on any hardware.

**Revision A is a small, four-layer first board that doubles as the development board.** It is meant to be built without testing on a ready-made board first (Design-Notes.md, decision D10). §13 lists what must be done before ordering it.

| On revision A | Left for a later board |
|---|---|
| FPGA, flash, 32 MB SDRAM | S/PDIF in and out, with its rate converter |
| Power, both audio clocks | Display header |
| STM32, USB-C | Encoder, infrared, analogue inputs |
| Four I2S headers, SPI host, I2C, 8 expansion pins | |

How sure each item is:

- **[D]** from the maker's data sheet or note (listed in §14)
- **[T]** checked with the FPGA tools
- **[S]** copied from the Streamer or V1 boards
- **[E]** our estimate or choice: review it

## 1. Rules that are easy to miss

1. **The 3.3 V supply must be up before the 1.1 V or 2.5 V supply.** The FPGA loads itself from flash as soon as its core and auxiliary supplies are good, so the flash must be working by then [D]. A supervisor chip does this (§4).
2. **Signals that leave the board go to FPGA banks 0 and 1 only.** The left and right banks can be overloaded or damaged if another powered board drives them while this one is off [D]. The pin plan already does this. The one exception is the serial header J704 (§8).
3. **Audio clocks to the converters never pass through the FPGA.** They go from oscillator to buffer to header.
4. **`AUD_MUTE` needs a 2.2 kΩ pull-up, not 10 kΩ.** While loading, the FPGA pulls its pins down with up to 150 µA [D]. With 10 kΩ, that could leave the line at only 1.8 V.
5. **Do not connect the FPGA balls marked RESERVED to anything** [D]. **CCLK needs a 1 kΩ pull-up, not a pull-down** [D] (§5).
6. **Never put a needed pull-up signal on STM32 pins PA8, PB15, PD0 or PD2.** They can have a pull-down at reset [D]. An earlier pin list had the FPGA's INITN on PD0, which could have stopped the FPGA from loading. §8 fixes this.
7. **Set the STM32's boot-selector option bit at first programming**, or the BOOT0 button does nothing [D].

## 2. Sheets

Follow the V10 template: page N uses references N00–N99.

| Page | Sheet | Refs | Content |
|---|---|---|---|
| 1 | root | – | sheet symbols |
| 2 | `Power_Input` | 2xx | DC input, protection, 5 V buck, 5 V select |
| 3 | `Power_Rails` | 3xx | 3.3 V, 1.1 V, 2.5 V, clean 3.3 V, supervisor, supply links |
| 4 | `FPGA_Power_Config` | 4xx | supply balls, decoupling, flash, straps, JTAG |
| 5 | `FPGA_IO` | 5xx | all FPGA I/O to net labels |
| 6 | `SDRAM` | 6xx | 32 MB SDRAM |
| 7 | `Controller` | 7xx | STM32G0B1, USB-C, SWD, debug UART, serial header |
| 8 | `Clocks` | 8xx | oscillators, buffers |
| 9 | `I2S_Headers` | 9xx | four 2×8 headers |
| 10 | `Control` | 10xx | SPI host, I2C, expansion, LEDs |

## 3. Main parts

| Function | Part | KiCad symbol / footprint | Notes |
|---|---|---|---|
| FPGA | LFE5U-85F-6BG381C, or 45F | `FPGA_Lattice:LFE5U-85F-6BG381x` / `Package_BGA:Lattice_caBGA-381_17x17mm_Layout20x20_P0.8mm` | The symbol's I/O balls match the tool's database [T]. No 45F symbol was found in KiCad: use the 85F one and leave K16 and K17 unconnected |
| Controller | STM32G0B1CET6 | `MCU_ST_STM32G0:STM32G0B1CETx` / `LQFP-48_7x7mm_P0.5mm` | **Not** the part ending in N, which has different pins |
| Flash | W25Q128JVSIQ, 16 MB | `Memory_Flash:W25Q128JVS` / `SOIC-8_5.3x5.3mm_P1.27mm` | |
| SDRAM | 16M × 16, 3.3 V, TSOP-54, 166 MHz grade | `Memory_RAM:MT48LC16M16A2TG` (standard pinout) / `TSOP-II-54_22.2x10.16mm_P0.8mm` | Candidates: AS4C16M16SA-6TCN, IS42S16160J-6TLI. LCSC marks W9825G6KH-6 "not recommended for new designs" |
| Bucks ×3 | TPS62933DRLR | `Regulator_Switching:TPS62933` / `Package_TO_SOT_SMD:SOT-583-8` | Wider input and more accurate than the ST1S40 (§4) |
| 2.5 V LDO | TLV75725PDBV | `Regulator_Linear` / SOT-23-5 | |
| Clean 3.3 V LDO | LP5907MFX-3.3 | `Regulator_Linear` / SOT-23-5 | 5.5 V maximum input [D] |
| Supervisor | TPS3839K33DBZR | `Power_Supervisor:TPS3839DBZ` / SOT-23 | 2.93 V falling, 200 ms, push-pull [D] |
| Clock buffers ×3 | NB3L553 | `OHDSP_V1_Symbols:IC-CLK-FANOUT-NB3L553` | As V1 and Streamer |
| Reset buffer | SN74LVC244APWR | `74xx:74HC244` / TSSOP-20 | Eight outputs, one per I2S header (§10) |
| Oscillators | 22.5792 and 24.576 MHz, 3.3 V CMOS | `OHDSP_V1_Symbols:XTAL-OSC-4PIN` | SiT8008BI-22-33E. "E" = output high-impedance when disabled; "2" = 3.2 × 2.5 mm [D] |
| USB-C | GCT USB4110 | footprint in `OHDSP-Electromech` | As Streamer |
| USB ESD | USBLC6-2SC6 | `OHDSP_Discretes` | |

**Libraries.** The template only accepts parts from `kicad-libs-v10`. All of these were added on 2026-12-23 by `tools/kicad-gen/addstock_tiledsp.py`.

## 4. Power

```
7–18 V DC ─► PTC, diode ─► buck ─► 5 V select ─► +5V ─┬─► buck ─► link ─► +3V3 ─┬─► supervisor ─► enables 1.1 V and 2.5 V
                      5 V DC (V1 PSU) ───┘            ├─► buck ─► link ─► +1V1  └─► LDO ─► link ─► +2V5 (FPGA auxiliary)
                                                      └─► LDO ─► +3.3VA (oscillators, clock buffers)
```

USB does not power the board. All these rail names already exist in `OHDSP_PWR_V10`.

### Loads

| Rail | Limits | First sizing [E] | Source |
|---|---|---|---|
| +5V | | 2.2 A | TPS62933, 3 A |
| +3V3 | 3.135–3.465 V | 1 A | TPS62933, 3 A |
| +1V1 | **1.045–1.155 V** [D] | 2 A | TPS62933, 3 A |
| +2V5 | 2.375–2.625 V [D] | 0.2 A | TLV75725, 1 A |
| +3.3VA | 3.0–3.6 V | 0.1 A | LP5907, 250 mA |

The FPGA core draws 212 mA before doing any work (85F, typical) [D]. **The working current is unknown.** Estimate it with Lattice's power calculator before laying out the PCB. The 3 A buck leaves room, but the copper and the FPGA's cooling depend on it. Revision A can then measure the real value (see the links below).

### Buck circuits

All three bucks are the **TPS62933DRLR**: 3.8–30 V input, 3 A [D]. It replaces the Streamer's ST1S40 for two reasons:

- The ST1S40's 18 V maximum input [D] leaves no margin on our 7–18 V supply.
- It is not accurate enough for +1V1 (table below).

| | 5 V | +3V3 | +1V1 |
|---|---|---|---|
| Input | VIN_DC | +5V | +5V |
| Output | 5.2 V | 3.30 V | 1.100 V |
| Top / bottom resistor | 110 k / 20 k | 36 k / 11.5 k | **7.5 k / 20 k, 0.1 %** |
| RT pin, speed [D] | open, 500 kHz | GND, 1.2 MHz | GND, 1.2 MHz |
| Inductor | 6.8 µH [D], Würth 74439346068 | 2.2 µH [D], Würth 74438357022 | 1.5 µH [E], Würth 74438357015 |
| Output capacitance, effective | 20 µF or more [D]: 3 × 22 µF, 16 V | 30 µF or more [D]: 3 × 22 µF, 10 V | 2 × 47 µF fitted [E] |
| Enable | 300 k from VIN_DC, 82 k to GND: on at 5.4 V, off at 4.8 V | 240 k from +5V, 91 k to GND: on at 4.2 V, off at 3.75 V | `PWR_OK` |
| Ripple current, worst case | 1.1 A | 0.5 A | 0.5 A |

| Pin, all three | Connect |
|---|---|
| 1 RT | as above |
| 2 EN | as above. **5.5 V maximum: never wire it straight to VIN_DC** [D] |
| 3 VIN | 2 × 10 µF + 100 nF, one 10 µF and the 100 nF right at the pin. 25 V parts or better on the 5 V buck |
| 4 GND | ground plane |
| 5 SW | inductor |
| 6 BST | 100 nF to SW [D] |
| 7 SS | 33 nF to GND: 4.8 ms start. Do not leave open [D] |
| 8 FB | divider; 10 pF across the top resistor, not fitted |

- **Inductors must stay useful up to 5.8 A**, the chip's highest current limit [D]. Compare parts by the current at which they lose 30 % of their inductance.
- **5 V inductor:** the 74439346068 reaches 11.3 A at 30 % loss, with 19.4 mΩ at most, so it wastes only about 0.1 W at 2.2 A [D]. It is 6.65 × 6.45 mm and **5.8 mm tall**. Footprint `Inductor_SMD:L_Wuerth_XHMI-6060`. Keep vias and sensitive tracks out from under it [D].
- Smaller or cheaper choices for the 5 V inductor, each with its own footprint: Würth 74438367068 (5.4 mm, 3.1 mm tall, 7.7 A, 48 mΩ, about 0.24 W), or Sunlord MWSA0603S-6R8MT (6 A, 48 mΩ), which leaves almost no current margin.
- EN pulls itself up and turns the chip on if left open [D]. That is why `PWR_OK` has a 100 kΩ pull-down.
- The 5 V buck runs at 500 kHz because 1.2 MHz would reach the chip's limit with a 7 V input.
- **Heat:** the package is small and has no thermal pad. Give each chip wide copper on GND, VIN and SW, with ground vias; the 5 V buck needs it most.
- **TI's component table starts at 3.3 V, so the 1.1 V values are ours.** Check them in TI's design tool, and test the load response on the first board.
- The **TPS62933F** has the same pins and keeps a constant switching frequency at light load. Try it if noise at light load is a problem.
- Alternatives for +1V1 only: Richtek RT6253BHGJ6F (different pins, new symbol needed), or TPS62903 (about ±0.9 % reference [D], leadless).

### Accuracy of +1V1

The FPGA allows ±5 % *including noise*, and Lattice recommends no more than 3 % for the whole regulator circuit [D].

| Error | TPS62933 | ST1S40, for comparison |
|---|---|---|
| Reference | 1.5 % at 0–85 °C, 2 % at −40–150 °C (chip temperature) [D] | 3 % over temperature [D] |
| Load regulation | 0.5 % allowed [E] | 0.5 % typical [D] |
| 0.1 % feedback resistors | 0.05 % | 0.05 % |
| Feedback pin leakage | 0.1 % | not included |
| 2 mΩ link at 2 A | 0.36 % | 0.36 % |
| **Total** | **2.5 %** (3.0 % at the extremes) | **3.9 %** |

### Power-up order

1. +5V, then +3V3, come up. The flash, STM32 and all FPGA I/O banks are now powered.
2. The supervisor waits until +3V3 passes its threshold, then about 200 ms more [D], and releases `PWR_OK`.
3. `PWR_OK` enables +1V1 and +2V5. Put 100 kΩ from `PWR_OK` to GND, so both stay off before the supervisor works.
4. The FPGA loads from flash.

### Supply links

Each of the three FPGA supplies reaches its rail through one link next to its regulator. **Leave the links unfitted at the factory**, so a wrong supply cannot destroy the FPGA. [E]

| Link | Part | Notes |
|---|---|---|
| R390 | 0 Ω 1206 | 3.3 V |
| R391 | **2 mΩ 1206**, with a test point at each end | 1.1 V. Also measures core current: 2 mV per amp |
| R392 | 0 Ω 0805 | 2.5 V |

- Take each regulator's feedback and output capacitors on the **regulator side** of its link. If feedback came from the far side, an open link would send the output to full voltage.
- At 2 A the 1.1 V link drops 4 mV. Do not use a larger value: the drop counts against the 3 % above.
- The supervisor watches the rail side of R390.

`PWR_OK` also drops if +3V3 sags, which restarts the FPGA cleanly.

| Check | Limit [D] | This design |
|---|---|---|
| Ramp speed, all supplies | 0.01–10 V/ms, rising steadily | Bucks: 4.8 ms soft start, so +3V3 at 0.69 V/ms and +1V1 at 0.23 V/ms. TLV757: 550 µs typical, 4.5 V/ms |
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

The RESERVED balls are transmitter outputs on the LFE5UM version, which Lattice says to leave open. The transceiver supply and input balls that must be grounded are already GND in the LFE5U symbol [D].

Lattice's values (FPGA-TN-02038, table 3.1) [D]:

| Rail | At the balls | Nearby |
|---|---|---|
| +1V1 | 20 × 100 nF, one per ball | 3 × 10 µF |
| +2V5 (VCCAUX) | 4 × 100 nF, one per ball | 10 µF, fed through a 120 Ω ferrite bead |
| +3V3, all banks | 18 × 100 nF, one per ball | 10 µF per bank; **22 µF on banks 2 and 3**, which drive the SDRAM |

- X5R or X7R, rated 6.3 V or more on +3V3. 100 nF in 0201 or 0402.
- That is 42 small capacitors, mostly under the FPGA on the bottom layer. Include them in the trial layout (§13).
- The ferrite bead goes on the FPGA side of R392, with a DC resistance of 0.1 Ω or less.

### Straps and configuration pins

| Pin | Ball | Connect |
|---|---|---|
| CFG_2 | R4 | GND |
| CFG_1 | T4 | 4.7 kΩ to +3V3 |
| CFG_0 | U4 | GND |
| PROGRAMN | W3 | 4.7 kΩ to +3V3; STM32 PC14 (open-drain); test point |
| INITN | V3 | 4.7 kΩ to +3V3; STM32 PC15 (open-drain); test point |
| DONE | Y3 | 4.7 kΩ to +3V3; STM32 PC13; test point |
| CCLK | U3 | flash CLK through 33 Ω at the FPGA; **1 kΩ to +3V3** at the flash |

CFG 010 selects loading from SPI flash. Checked on 2026-12-23 against FPGA-TN-02038 v2.1 and FPGA-TN-02039 v2.6 [D]. The 2014 note used earlier had a pull-down on CCLK, and both current notes ask for a pull-up.

**Rules for the STM32 firmware** [D]:

- Do not pull PROGRAMN low until all supplies are stable, nor while INITN is still low from an earlier restart.
- Holding INITN or DONE low stops the FPGA from starting. Leave both as inputs in normal use.
- INITN stays low when the flash is blank. That is normal on a new board.

### Flash

| W25Q128JV pin | Signal | FPGA ball | Extra |
|---|---|---|---|
| 1 /CS | `FLASH_CSN` | R2 | 4.7 kΩ to +3V3 |
| 2 IO1 | `FLASH_MISO` | V2 | 10 kΩ to +3V3 |
| 3 IO2 | `FLASH_WPN` | Y2 | 10 kΩ to +3V3 |
| 5 IO0 | `FLASH_MOSI` | W2 | 10 kΩ to +3V3 |
| 6 CLK | `FLASH_CLK` | U3 (CCLK) | 33 Ω at the FPGA, 1 kΩ to +3V3 at the flash |
| 7 IO3 | `FLASH_HOLDN` | W1 | 10 kΩ to +3V3 |

After loading, the design reaches the flash clock only through the FPGA's `USRMCLK` block. That needs `MASTER_SPI_PORT=DISABLE`, which `reva.lpf` sets [T]. Its `USRMCLKTS` input must come from a signal, not a constant [D].

**Loading speed: 19.4 MHz**, set in `reva.lpf`; a 1.24 MB image takes about 0.5 s. The earlier 62 MHz was too fast: the FPGA needs data 5 ns before the clock edge [D], which leaves the flash only about 3 ns to answer [E]. Images also load with the flash's slow read command (03h) by default [D].

### JTAG

Shared by the STM32 and a header. The STM32 keeps its pins high-impedance when not using them.

| Signal | Ball | Pull [D] | STM32 |
|---|---|---|---|
| TCK | T5 | 4.7 kΩ to GND | PD1 |
| TMS | U5 | 4.7 kΩ to +3V3 | PF0 |
| TDI | R5 | 4.7 kΩ to +3V3 | PF1 |
| TDO | V4 | 4.7 kΩ to +3V3 | PB11 |

## 6. FPGA I/O (`FPGA_IO`)

The full list is in **[FPGA-Pins-RevA.csv](FPGA-Pins-RevA.csv)**: 108 signals with ball, bank, direction and drive strength. The matching tool constraints are in `hdl/boards/reva.lpf`.

| Bank | Side | Used / available | Signals |
|---|---|---|---|
| 0 | top | 25 / 27 | I2S 1, 2, 5 and 6, I2S reset, SPI host, mute, external clock |
| 1 | top | 26 / 33 | I2S 3, 4, 7 and 8, expansion |
| 2 | right | 21 / 32 | SDRAM clock, address, control |
| 3 | right | 18 / 33 | SDRAM data |
| 6 | left | 9 / 33 | audio clock, STM32 |
| 7 | left | 4 / 32 | LEDs |
| 8 | bottom | 5 / 13 | flash |

**Checked with the tools [T]:** a test design using every pin routes and packs on both the 85F and 45F, and the bit clocks of I2S 1–4 can be used as real clocks. I2S 5–8 have no dedicated clock pin: this board supplies their clocks.

**Pins chosen by the layout.** `hdl/boards/reva_layout_pins.json`, written by the board's `pcb/pinopt.py`, overrides the choices in `reva_pins.py`.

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

**Not fitted on revision A:** `AUX1`–`AUX6`, `IR_IN`, `DISP_*` and `ENC_*`. Give those pins no-connect flags. They stay in the table so that a later board keeps the same firmware pins.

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
| 41 | PD3 | `I2C_RSTN` | open-drain, 10 kΩ to +3V3; I2C header only |
| 42 | PB3 | `ENC_SW` | |
| 43, 44 | PB4, PB5 | `ENC_A`, `ENC_B` | TIM3 encoder mode |
| 45, 46 | PB6, PB7 | `I2C_SCL`, `I2C_SDA` | 2.2 kΩ to +3V3 |
| 47, 48 | PB8, PB9 | `DBG_TX`, `DBG_RX` | USART3 |

- **On the full design every pin is used.** Revision A leaves 15 free.
- **Serial header (J704).** Lets a 3.3 V USB serial adapter talk to the FPGA before any STM32 firmware exists; the PC tool then works as it does on a ULX3S. Put **2.2 kΩ in series with STM32 PA9**, with the header on the FPGA side through 330 Ω, so the adapter wins if both drive the line. FPGA `mcu_tx` goes to PA10 and, through 330 Ω, to the header. [E]
- Power the board before plugging in the serial adapter: these FPGA pins are on the left side (rule 2).
- No crystal: the STM32 trims its clock from USB. Audio does not depend on it.
- USB-C: 5.1 kΩ from each CC pin to GND.
- **The FPGA alone drives `AUD_MUTE`.** The STM32 can only ask for mute, so a crashed STM32 cannot stop the audio.

## 9. Clocks

Copy the Streamer's circuit (its Design-Notes.md §4i) [S]:

- Two oscillators, enabled alternately by `MCLK_SEL` and an NC7SZU04 inverter. Low selects 22.5792 MHz.
- Each output through 33 Ω to `MCLK_MUX`, which feeds all three NB3L553 buffers.
- Everything on this sheet runs from +3.3VA.
- Feed each oscillator through its own 600 Ω ferrite bead, with 1 µF and 100 nF at its supply pin [D].

| Buffer | Outputs go to |
|---|---|
| U802 | I2S headers 1–4, each through a fitted 0 Ω link and 33 Ω |
| U803 | FPGA `mclk` (ball G2) through 33 Ω; a test point; two not connected |
| U804 | I2S headers 5–8, each through a fitted 0 Ω link and 33 Ω |

- The FPGA makes its internal clock with ×4: 98.304 or 90.3168 MHz. The same settings suit both oscillators.
- **External clock option:** header 1's MCLK pin also goes to FPGA `mclk_ext` (ball A6) through a 0 Ω link that is *not* fitted. Fit it, and remove header 1's buffer link, to run the DSP from another board's clock. The other headers would then still carry this board's own clock.

## 10. I2S headers

I2S 1–4 are V2 2×8 headers with four data lines. I2S 5–8 are V1-style 2×5 headers with one. Pinouts are in CONNECTORS.md.

- 33 Ω in series on every clock and data line, near the FPGA. When a line is an input, the resistor belongs at the sending board.
- **Reset:** the FPGA drives one line, `I2S_RSTN`, into an SN74LVC244A buffer. Each of its eight outputs feeds one header through 1 kΩ. A shorted, faulty or unpowered board then only affects its own reset. The buffer's outputs are safe when a powered board is joined to ours while it is off [D].
- 10 kΩ from `I2S_RSTN` to GND holds every converter in reset until the FPGA has loaded.
- **Pin 10 of I2S 5–8 is an option:** reset through 1 kΩ (fitted), or GND as on V1 through 0 Ω (not fitted). The reset setting is safe with every V1 board. The GND setting is **not** safe with the CoreOne-xCORE200 2.1, which has a data line there; see CONNECTORS.md.
- Every data line can be an input or output, set by the design.
- **This board and the Streamer can both drive MCLK.** Remove the MCLK link at one end before joining them.
- Add ESD protection if cables leave the case [E].

## 11. S/PDIF (later board)

Not on revision A. The expansion header has enough pins to try it on a small add-on board. Keep these findings:

- The SRC4392IPFBR (about $17) combines a receiver with a sample rate converter. RS lists the tray version (no R) as discontinued.
- It needs 1.8 V as well as 3.3 V, and I2C set-up by the STM32 before it passes any audio [D].
- Tie BGND (44) to AGND (10), then to the ground plane. CPM (18) high selects I2C. Its MCLK can come from our clock buffer [D].
- Coaxial in: 75 Ω to GND, then 100 nF to RX+, with RX− to GND through 100 nF [D].
- Coaxial out from the FPGA: 240 Ω in series, 110 Ω to GND, 100 nF. About 0.5 V into 75 Ω [E].

The full pin table is in git history, commit `05447c1`.

## 12. Control and user connections

- **SPI host in, 2×6:** this board is the *slave*. FPGA `host_sck`, `host_mosi`, `host_miso`, `host_csn`, 33 Ω on MISO. RST and MUTE: bring to test points on revision A.
- **I2C, 2×4:** for external converters. `I2C_RSTN` on RST, `AUD_MUTE` on MUTE. This reset comes from the STM32 and is separate from the I2S headers.
- **Mute:** `AUD_MUTE` is high when muted, as on V1. 2.2 kΩ to +3V3.
- **LEDs:** 4 on the FPGA, 2 on the STM32, 1 on +3V3; 1 kΩ each.
- **Expansion:** 8 FPGA pins, 33 Ω each.

## 13. PCB, checks and first power-up

### PCB

| Item | Choice |
|---|---|
| Layers | Four: signals, ground, power, signals [E] |
| Size | 100 × 100 mm at most; smaller if the headers allow |
| FPGA fan-out | 0.8 mm ball pitch. Via and track sizes to match the chosen factory's standard process |
| Assembly | Factory-fitted, because of the BGA. Fit one or two boards first |

Four layers looks possible because only 108 of 203 I/O pins are used, and the first layout confirms it: every connection routes ([PCB-Layout.md](../DEV-DSP-ECP5-RevA/PCB-Layout.md)). Two places decide it:

- **1.1 V to the 20 core balls.** They sit in the middle of the FPGA. The power layer needs a wide 1.1 V area there, with 2.5 V and 3.3 V around it.
- **The SDRAM.** Its 39 signals need unbroken ground beneath them. Do not let them cross gaps in the power layer without ground next to them.

Placement: SDRAM on the FPGA's right, flash below, I2S headers above, STM32 and clocks on the left. Keep the clock parts away from the bucks and the SDRAM.

### Before layout

- [x] ERC clean, and the netlist checked with the template's `verify.py`
- [x] FPGA balls in the netlist match FPGA-Pins-RevA.csv exactly
- [x] `python hdl/boards/reva_pins.py --check` passes, with the pins chosen by the layout
- [x] Every RESERVED ball left open (the symbol marks them "no connect")
- [x] 2.2 kΩ on `AUD_MUTE`; 0.1 % resistors on 1.1 V; 1 kΩ pull-**up** on CCLK
- [x] More accurate 1.1 V buck chosen (§4)
- [ ] All three buck circuits checked in TI's design tool
- [ ] Power, straps, flash and JTAG compared with the ULX3S's open schematic, which uses the same FPGA package

### Before ordering

- [x] Trial layout fits four layers at 100 × 100 mm (2026-12-23, [PCB-Layout.md](../DEV-DSP-ECP5-RevA/PCB-Layout.md)). Its open items must be closed too
- [x] Lattice FPGA-TN-02038 and FPGA-TN-02039 read, and straps, DONE and flash confirmed (2026-12-23)
- [ ] Core current estimated with Lattice's power calculator
- [ ] A complete FPGA image built for this board, not only the pin test: DSP, host link, I2S ports and this board's clock
- [ ] That image tested through its pins in simulation, as `sim/board_test.py` does for the ULX3S
- [ ] Every *check* or *confirm* item here closed

### First power-up

Test points: every regulator output and rail, `PWR_OK`, INITN, DONE, PROGRAMN, MCLK and one BCLK.

1. All links open. Check 5 V, then 3.3 V at the regulator, then +3.3VA.
2. Fit R390 (3.3 V). `PWR_OK` should go high after about 0.2 s. Check 1.1 V and 2.5 V at their regulators.
3. Power off. Fit R391 and R392. Power on with a current limit and watch the core current.
4. Read the FPGA's ID over JTAG, then load an image over JTAG into the FPGA's memory. Neither the flash nor the STM32 is needed.
5. Connect a serial adapter to J704 and run `tiledsp info`.
6. Then try, in order: loading from flash, clocks, I2S, STM32, SDRAM.

### Open items

1. Bucks: check all three circuits in TI's design tool (§4).
2. Core current of the 85F at full load.
3. ~~Oscillator part~~ chosen, §3.
4. ~~TPS3839 part number~~ chosen, §3.
5. SDRAM part choice, then its data sheet against the KiCad symbol.
6. NB3L553 data sheet: it could not be opened. The circuit relies on the V1 and Streamer designs.
7. Boxed 2×8 header footprint. `CONN_DIL_2X8_BOX_1MM` is now in the library; check it before use.
8. Fit the 85F or the 45F on the first boards. The 85F has room for FIR and delay; the 45F may be cheaper, and holds 12 tiles.
9. SDRAM and TDM logic is not written, so those pins are planned but untested.

## 14. Sources

| Document | Used for |
|---|---|
| Lattice FPGA-DS-02012 **v3.4**, September 2025 | supplies, power-up order, ramp limits, pin rules, currents |
| Lattice FPGA-TN-02038 **v2.1**, September 2025 | straps, JTAG, decoupling, regulator accuracy |
| Lattice FPGA-TN-02039 **v2.6**, October 2026 | loading from flash, start-up pins |
| Project Trellis pin database, OSS CAD Suite 2026-12-21 | FPGA balls, banks and clock pins |
| KiCad 10 libraries | FPGA supply balls, chip pin numbers |
| ST DS13560 (STM32G0B1) and ST1S40 data sheets | pins, reset behaviour, buck comparison |
| TI TPS62933 (SLUSEA4D), August 2022 | all three bucks |
| Würth 74439346068, 74438367068 data sheets | 5 V inductor |
| TI SRC4392 (SBFS029D), TLV757P, LP5907 data sheets | regulators; S/PDIF for a later board |
| Streamer `Design-Notes.md` | headers, clocks, USB |
| Distributor web pages, seen 2026-12-22 | stock, price and status. Undated and sometimes contradictory: check again |
