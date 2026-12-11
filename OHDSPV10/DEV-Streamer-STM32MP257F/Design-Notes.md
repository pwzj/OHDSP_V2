# OHDSP V10 – Streamer (STM32MP257F) – Design Notes

Status: architecture / pre-schematic. Everything below the "Decisions" heading is a proposal to review before any schematic capture.

Reference design: ST **MB1936** (the STM32MP257F-EV1 motherboard, the Altium project converted to KiCad in `F:\OHDSP-CLAUDE-DEV\Temp\MB1936E`). It uses the same STM32MP257FAI3 (TFBGA436, 18 × 18 mm, 0.8 mm pitch), so its power, DDR4, Ethernet and USB sheets are the parts to copy from.

---

## 1. Target spec

| Item | Proposal |
|---|---|
| Board | 100 × 100 mm, same outline and style as the V1 boards (boxed 2.54 mm headers on the edges) |
| MPU | STM32MP257FAI3, 2 × Cortex-A35 @ 1.5 GHz + Cortex-M33 |
| RAM | 1 × DDR4 x16, **MT40A1G16TB-062E IT:F (2 GB)**, the same part as EV1. MT40A512M16 (1 GB) has the same 96-ball pinout; check its package size before using it. The MPU runs it in 16-bit mode. |
| Storage | microSD on SDMMC1 (boot and development) + optional eMMC on SDMMC2 (DNP on first build) |
| Ethernet | 1 × Gigabit: ETH1 RGMII → RTL8211F-CG → RJ45 with magnetics. This is EV1's `Ethernet1` sheet. |
| USB host | USBH_HS (USB 2.0 HS) → USB-A with a current-limited power switch |
| USB device | USB3DR in device mode (USB 2.0 lines only) → USB-C with 5.1 kΩ CC pull-downs. Also used for DFU flashing (STM32CubeProgrammer) and can act as a USB audio gadget (UAC2). |
| Audio | 3 × I2S headers, each with 4 data lines, MCLK, BCLK, LRCLK and a reset (pinout in §3) |
| Control | 4 × SPI (2×6 boxed) + 4 × I2C (2×4 boxed) control headers, with the V1 CoreOne-xCORE200 pinout (§4a) |
| Extras | SPDIF RX input (optional), master audio clock, UART console header, SWD/JTAG, boot-mode switch, reset and user buttons, LEDs |
| Power | 5 V in → STPMIC25 (the "STPMIC2" on EV1) for all rails, including DDR4 VDD/VPP/VTT/VREF |
| PCB | 6 layers, through vias only (0.2 mm drill / 0.4 mm pad), 0.09–0.1 mm track/gap under the BGA. These are EV1's rules, and JLC/PCBWay can build them. |

## 2. Spotify note (affects software, not hardware)

"Spotify for Developers" (the Web API / Web Playback SDK) cannot turn a device into a streaming endpoint. There are two routes:

- **Official Spotify Connect:** the Spotify eSDK. This needs a commercial partner agreement and certification.
- **Open source:** `librespot` (or `raspotify`/`spotifyd`) on Linux. It works with Premium accounts and is what most DIY streamers use. A Cortex-A35 with 1–2 GB of RAM is plenty.

Neither route changes the hardware below.

## 3. I2S header – V2 definition

V1 (DSP-ADAU1452, P507 etc.) uses a 2 × 5 boxed header with ground on the odd pins and signals on the even pins: MCLK, LRCLK, BCLK, SDATA, GND.

V2 proposal: a **2 × 8 boxed header** with the same signal–ground arrangement and the same signal order, extended with three more data lines and a reset.

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 2 | MCLK |
| 3 | GND | 4 | LRCLK |
| 5 | GND | 6 | BCLK |
| 7 | GND | 8 | SD0 |
| 9 | GND | 10 | SD1 |
| 11 | GND | 12 | SD2 |
| 13 | GND | 14 | SD3 |
| 15 | GND | 16 | /RST (active low, open-drain with pull-up) |

- Put 33 Ω series resistors at the source on every clock and data line, as on V1.
- Logic level is 3.3 V: all the GPIO banks used below run from VDD/VDDIO3/VDDIO4 = 3.3 V.
- Footprint: `OHDSP-V1-Footprints:CONN_DIL_2X08` (converted V1 library). A boxed version (`CONN_DIL_2X8_BOX_1MM`) still needs to be created; V1 has boxed versions for 2×4, 2×5, 2×6, 2×7 and 2×10 only.
- Open question: should a V1 2 × 5 cable be able to plug into pins 1–10? With this pinout it cannot, because V1 pin 10 is GND and V2 pin 10 is SD1. A 2 × 9 variant that keeps pin 10 = GND would allow it.

### How 4 data lines are made per header

Each SAI has two sub-blocks (A and B), and each sub-block drives one data line. Each line can be TX or RX, and both lines share the SAI's clocks. Four lines on one clock set needs two peripherals locked together:

| Header | Clock master | Extra 2 lines | SD line directions |
|---|---|---|---|
| **H1** | SAI1 (block A provides MCLK/SCK/FS; block B synchronous) | SAI4 A+B, synchronised to SAI1 | each line selectable TX/RX |
| **H2** | SAI2 (block A master; block B synchronous) | SAI3 A+B, synchronised to SAI2 | each line selectable TX/RX |
| **H3** | I2S3 full-duplex (SDO + SDI) | I2S1 full-duplex in slave mode; its CK/WS pins are tied on the board to I2S3 CK/WS | SD0/SD1 = out, SD2/SD3 = in (fixed) |

That uses all 4 SAIs and 2 of the 3 SPI/I2S blocks: 12 data lines from the 14 available.

- Each SAI line also supports TDM (up to 16 slots), so a single header can carry many more channels if the downstream DSP board accepts TDM.
- SAI-to-SAI internal synchronisation (`SAI_GCR.SYNCIN`; the `st,sync` property in the Linux stm32-sai driver) is still unconfirmed for STM32MP25, so the board does not depend on it. 0 Ω links (below) allow any of the clocking arrangements.

### 0 Ω clock-link options (decided 2026-12-11)

Every header has a single BCLK/LRCLK/MCLK net. Each peripheral that could drive or receive those clocks reaches the net through its own 0402 0 Ω link, and the 33 Ω source resistor sits on the header side of the junction. Fitting a different set of links changes which peripheral is the clock master, or whether all of them are slaves to an external board. No board respin is needed.

| Header | Net | Link to | Pin | Fitted by default |
|---|---|---|---|---|
| H1 | BCLK | SAI1_SCK_A | PD10 | ✔ |
| H1 | BCLK | SAI4_SCK_A | PK2 | ✖ (fit if SAI4 runs as a slave on external pins) |
| H1 | LRCLK | SAI1_FS_A | PD8 | ✔ |
| H1 | LRCLK | SAI4_FS_A | PK4 | ✖ |
| H2 | BCLK | SAI2_SCK_A | PJ11 | ✔ |
| H2 | BCLK | SAI3_SCK_B | PC8 | ✖ |
| H2 | LRCLK | SAI2_FS_A | PG2 | ✔ |
| H2 | LRCLK | SAI3_FS_B | PC4 | ✖ |
| H3 | BCLK | I2S3_CK | PB7 | ✔ |
| H3 | BCLK | I2S1_CK | PD11 | ✔ (I2S1 is a slave and must see the clock) |
| H3 | LRCLK | I2S3_WS | PB1 | ✔ |
| H3 | LRCLK | I2S1_WS | PD2 | ✔ |
| all | MCLK | SAI/I2S MCLK output | see §4 | ✖ |
| all | MCLK | clock fan-out buffer output | – | ✔ |

Supported modes with no hardware change beyond links:

1. **Internal sync:** only the master SAI's links are fitted; the slave SAI is synchronised inside the MPU.
2. **External-pin sync:** the slave SAI's links are also fitted. The slave SAI runs in slave mode and reads the same BCLK/LRCLK on its own pins.
3. **Header slave:** the MPU runs all SAIs as slaves. An external DSP board (V1 ADAU1452 etc.) drives BCLK/LRCLK into the header, and the MCLK buffer link can be removed.
4. **Split domains:** remove the slave SAI's links and use it independently, for example with the two extra data lines on another rate. Those lines still appear on SD2/SD3 of the same header.

### Master clock

Spotify plays at 44.1 kHz, so two clock families are needed. Proposal: fit two low-jitter oscillators, **22.5792 MHz and 24.576 MHz**, selected by a GPIO. The selected clock:

- feeds `AUDIOCLK` (PF13) as the SAI kernel clock, and
- feeds a clock fan-out buffer (an NB3L553 as on V1, or similar) that drives each header's MCLK pin.

A 0 Ω option per header lets the SAI's own MCLK output drive that header's MCLK pin instead. With this arrangement all three headers are clocked from one source, and V1 DSP boards can run as clock slaves.

## 4. Pin allocation (first pass, checked for conflicts)

Generated from ST's pin database (`STM32_open_pin_data/mcu/STM32MP257FAIx.xml`). These pins are reserved and kept exactly as EV1 uses them: ETH1 RGMII, USART2 console, I2C7 (PMIC), SDMMC1/SDMMC2 (all of port E) and PF10 VBUS sense.

| Function | Signal | Pin / Ball |
|---|---|---|
| **H1** MCLK | SAI1_MCLK_A | PD3 / C15 |
| H1 BCLK | SAI1_SCK_A | PD10 / D13 |
| H1 LRCLK | SAI1_FS_A | PD8 / C13 |
| H1 SD0 | SAI1_SD_A | PD9 / B13 |
| H1 SD1 | SAI1_SD_B | PD4 / C14 |
| H1 SD2 | SAI4_SD_A | PD1 / E15 |
| H1 SD3 | SAI4_SD_B | PB5 / B11 |
| **H2** MCLK | SAI2_MCLK_A | PJ13 / M4 |
| H2 BCLK | SAI2_SCK_A | PJ11 / M5 |
| H2 LRCLK | SAI2_FS_A | PG2 / Y4 |
| H2 SD0 | SAI2_SD_A | PJ12 / L2 |
| H2 SD1 | SAI2_SD_B | PA10 / U13 |
| H2 SD2 | SAI3_SD_A | PF7 / T9 |
| H2 SD3 | SAI3_SD_B | PC7 / Y8 |
| **H3** MCLK | I2S3_MCK | PB11 / B12 |
| H3 BCLK | I2S3_CK (+ I2S1_CK PD11/E13 tied) | PB7 / D12 |
| H3 LRCLK | I2S3_WS (+ I2S1_WS PD2/E14 tied) | PB1 / D11 |
| H3 SD0 (out) | I2S3_SDO | PB8 / G11 |
| H3 SD1 (out) | I2S1_SDO | PI5 / H5 |
| H3 SD2 (in) | I2S3_SDI | PB10 / A11 |
| H3 SD3 (in) | I2S1_SDI | PF12 / K3 |
| Header resets | GPIO | PG14, PG15, PI6 (provisional) |
| Audio clock in | AUDIOCLK | PF13 / L4 |
| SPDIF in | SPDIFRX_IN0 | PI10 / G16 |
| Control headers | 4 × SPI + 4 × I2C | see §4a (replaces the single I2C1/SPI4 control header of the first pass) |
| Console | USART2 TX / RX | PA4, PA8 (EV1) |
| PMIC | I2C7 SCL / SDA | PD15, PD14 (EV1) |
| Ethernet | ETH1 RGMII + MDIO, PHY reset, PHY interrupt | as EV1 (PA11–15, PC0–2, PF0–3, PH9–13); reset PJ9, interrupt PA12 |
| SD card | SDMMC1 | PE0–PE5 (VDDIO1, switchable 3.3/1.8 V) |
| eMMC | SDMMC2 | PE6–PE15 (VDDIO2) |
| SD card detect | GPIO | move from PD9, which is now H1 SD0, to a free pin |
| H1 clock-link option | SAI4_SCK_A / SAI4_FS_A | PK2 / PK4 (0 Ω to H1 BCLK/LRCLK, DNP) |
| H2 clock-link option | SAI3_SCK_B / SAI3_FS_B | PC8 / PC4 (0 Ω to H2 BCLK/LRCLK, DNP) |
| H3 slave clocks | I2S1_CK / I2S1_WS | PD11 / PD2 (0 Ω to H3 BCLK/LRCLK, fitted) |

About 65 GPIO remain free after this allocation and the §4a headers, including all of PZ and most of PK, PI and PJ.

QSPI NOR is dropped; boot is from SD or eMMC. This frees PD0–PD7. EV1's ETH2/ETH3, PCIe, display, camera and FDCAN are not used.

### 4a. SPI / I2C control headers (added 2026-12-11) – `KiCad-Project/Headers.kicad_sch`

The pinout copies V1 CoreOne-xCORE200 (P405 SPI, P404 I2C) and uses boxed 2.54 mm headers (`CONN_DIL_2X6_BOX_1MM`, `CONN_DIL_2X4_BOX_1MM`).

| Header | Pinout |
|---|---|
| SPI 2×6 | 1/3/5/7/9/11 GND · 2 MISO (33 Ω series) · 4 SCLK · 6 MOSI · 8 CS · 10 RST · 12 MUTE |
| I2C 2×4 | 1/3/5/7 GND · 2 SDA · 4 SCL · 6 RST · 8 MUTE |

| Ref | Bus | SCK / SCL | MOSI / SDA | MISO | NSS (CS) | RST |
|---|---|---|---|---|---|---|
| J301 | SPI2 | PB0 / C11 | PB2 / C10 | PB6 / C12 | PB3 / E10 | PG5 |
| J302 | SPI4 | PA6 / V14 | PA5 / Y13 | PJ15 / K2 | PA9 / T12 | PG6 |
| J303 | SPI5 | PB15 / AB4 | PG3 / W4 | PG4 / AA4 | PC11 / AB7 | PG7 |
| J304 | SPI7 | PB13 / D19 | PG11 / J4 | PA2 / W13 | PI1 / H6 | PG8 |
| J305 | I2C1 | PA3 / T14 | PJ10 / M3 | – | – | PG9 |
| J306 | I2C3 | PC12 / Y7 | PG0 / W7 | – | – | PG10 |
| J307 | I2C4 | PC6 / AA10 | PA1 / V15 | – | – | PG12 |
| J308 | I2C5 | PH6 / AA14 | PH2 / V13 | – | – | PG13 |

- **MUTE:** one shared GPIO, `CTRL_MUTE` on PI0, with a 10 k pull-up so external boards stay muted until Linux drives it. This matches V1's shared AUD_MUTE.
- **RST:** one GPIO per header, active low, with a 10 k pull-up.
- **Pull-ups:** each I2C has 2.2 k pull-ups on SDA and SCL to VDDIO. V1 fitted one on SDA only.
- **NSS:** the hardware NSS pin is used as CS; it can be driven as a GPIO CS in the device tree.
- **More headers if wanted:** SPI8 (PZ pins), I2C6 and I2C8 are also free.
- **Still to confirm:** VDDIO is 3.3 V for these banks; external 5 V boards need level shifting.

## 4b. DDR4 – `KiCad-Project/DDR.kicad_sch` (added 2026-12-11)

- U201 is **MT40A1G16TB-062E IT:F** on byte lanes 0/1, with U1 unit 6 (the MPU DDR PHY) moved to this sheet from the root.
- Every MPU-ball ↔ DDR-ball pairing was copied from EV1's U29, the chip on lanes 0/1. The ADDR/CMD swizzle, DQ bit swaps and DQS/DM lanes are ST's verified mapping. An exported-netlist check found all 49 signal nets identical to EV1's U27↔U29.
- **Unused (no-connect, as on EV1):** DDR_A1/A6/A7/A16/A19. Lanes 2/3 (DQ16–31, DQM2/3, DQS2/3) are also left open for 16-bit mode; confirm this against ST's DDR guidelines (AN5726 or the current equivalent) before layout.
- **Passives, all as EV1:**
  - 24 × 56 Ω ADDR/CMD/control terminations to VTT_DDR.
  - 100 Ω across CLK_P/N.
  - 240 Ω 1 % ZQ on the DDR4 (R201) and on the MPU (R202).
  - 10 k pull-down on DDR_RESETN.
  - TP201 on the MPU's internal DDR_VREF ball.
  - DDR4 VREFCA from the PMIC's REFDDR (VREF_DDR).
  - DDR4 PAR and TEN tied to GND; ALERT_n NC.
- **Decoupling (EV1's per-chip set):**
  - VDD_DDR: 8 × 100 nF + 3 × 10 µF.
  - VPP_DDR: 2 × 100 nF.
  - VREF_DDR: 2 × 100 nF.
  - VTT_DDR: 10 × 100 nF + 2 × 10 µF.
  - The MPU's VDDQDDR/VDDA18DDR balls are in other units and will be decoupled on the MPU power sheet.
- ERC on /DDR/ shows 0 violations.

## 5. Power

**Implemented in `KiCad-Project/Power.kicad_sch`.** It is ERC-clean, and an exported netlist was checked against the generator's connection list (253 pin connections, 52 nets). The circuit is EV1's `Power_PMIC`, simplified as follows:

- **Input:** J101 screw terminal 7–18 V → F101 PTC → D101 B340A reverse-polarity diode → VIN_DC → **ST1S40IPUR** 3 A buck (L101 3.3 µH WE-LQS 5040, 110 k/20 k divider = 5.2 V, the same as EV1).
- **Alternative 5 V input:** J102 (for example from the V1 PSU board). JP101 selects the +5 V source: 1-2 = external 5 V, 2-3 = on-board buck. This is EV1's JP4 arrangement.
- **STPMIC25APQR** (U101). This is the A-variant NVM used on the DDR4 EV1. The rails, inductors and output capacitors match EV1 one-for-one, with the current-sense shunts and CN10 measurement header replaced by direct connections:

| PMIC output | Rail | Inductor / caps |
|---|---|---|
| BUCK1 | VDDCPU | 0.68 µH DFE201610E, 4 × 22 µF |
| BUCK2 | VDDCORE | 0.68 µH DFE252012F, 5 × 22 µF |
| BUCK3 | VDDGPU | 0.68 µH DFE252012F, 5 × 22 µF |
| BUCK4 | VDDIO (3.3 V MPU I/O) | 2.2 µH DFE201610E, 4 × 22 µF |
| BUCK5 | +1V8 | 2.2 µH DFE201610E, 4 × 22 µF |
| BUCK6 | VDD_DDR (1.2 V) | 0.68 µH DFE201610E, 4 × 22 µF |
| BUCK7 | +3V3 (peripherals) | 0.68 µH DFE201610E, 4 × 22 µF |
| LDO1 | VDDA1V8_AON (via 0 Ω) | 4.7 µF |
| LDO2 | VDD_EMMC | 4.7 µF |
| LDO3 | VTT_DDR (from VDD_DDR) | 10 µF in / 10 µF out |
| REFDDR | VREF_DDR (via 0 Ω) | 1 µF |
| LDO4 | VDD3V3_USB | 4.7 µF |
| LDO5 | VPP_DDR (2.5 V) | 4.7 µF |
| LDO6 | VDD_LDO6 (spare) | 4.7 µF |
| LDO7 / LDO8 | VDD_SDCARD / VDDIO_SDCARD | 4.7 µF each; LDO78IN from +5 V (R106), or +3V3 via R107 (DNP) |

- **Control:** POWER button on PONKEYn, I2C7 with 1.5 k pull-ups to VDDIO, and INTn → `PMIC_INTn` (PA0). WAKEUPn, RSTn → NRST, and PWRCTRL1/2/3 → PWR_ON / PWR_CPU_ON / NRSTC1MS each go through 0 Ω links, as on EV1.
- **Availability (checked 2026-12-11):** STPMIC25APQR is Active on st.com and stocked at DigiKey and Mouser. DigiKey quotes a 24-week factory lead time, so buy early. ST1S40IPUR and the Murata DFE inductors are standard catalogue parts.
- **Still open:** the PTC part number (it needs ≥ 24 V rating; EV1's 0ZCG0260FF2C is only 8 V), and checking the STPMIC25 A-variant NVM default voltages against AN6198.
- **Not yet done:** MPU decoupling, which is EV1's `Power_MPU` sheet of 0201 caps per supply ball. It goes on the MPU sheet when the MPU power pins are wired.

USB-A host 5 V will be fed from +5 V through a current-limited switch (STMPS2151/2252) on the USB sheet.

5 V input current budget: about 2.5 W for MPU + DDR + PHY, plus 2.5 W for USB host → **5 V / 2 A minimum, 3 A recommended**.

Power input as implemented: 7–18 V on J101 through the on-board buck, or 5 V on J102 (for example from the V1 PSU-5V-6V-Dual9V), selected by JP101. Powering from the USB-C device port is not provided.

## 6. Layout notes for 100 × 100 mm

- Floorplan: MPU in the centre-left with DDR4 immediately beside it (single chip, point-to-point, no fly-by). PMIC and inductors next to the MPU power balls. RJ45, USB-A and USB-C on one edge; the three I2S headers and the control header on the other edges, as on V1.
- Stackup (EV1-like): L1 signal, L2 GND, L3 signal (DDR), L4 power, L5 GND, L6 signal. Controlled impedance: 50 Ω single-ended, 90 Ω USB differential, 100 Ω Ethernet differential, DDR4 impedances and length matching per ST's STM32MP2 DDR routing application note (look up the current AN number).
- DDR4 configuration for TF-A/OP-TEE must be generated with the STM32CubeMX DDR tool for the 16-bit, single-chip setup.

---

## 7. Libraries (`kicad-libs-v10`)

All parts used by this project now come from `kicad-libs-v10`. The project's lib tables no longer point at `OHDSP-V1-REL`.

| Library | Contents |
|---|---|
| `OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym` | All 174 V1 symbols (`MyKiCadLibs-Lib.lib`), converted to KiCad 10 format with `kicad-cli sym upgrade`. Footprint fields now point at `OHDSP-V1-Footprints`. |
| `OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym` | The 90 V1 power symbols plus the V10 rails (VDDCPU, VDDCORE, VDD_DDR, VPP_DDR, VTT_DDR, VREF_DDR, VDDIO, VDDA1V8_AON, VDD3V3_USB, VDD_SDCARD, VDDIO_SDCARD, VDD_EMMC, VDD_LDO6, VIN_DC, VBAT). |
| `OHDSP_IC_Power/OHDSP_IC_Power.kicad_sym` | **New:** STPMIC25APQR and ST1S40IPUR, with typed pins (power_in/out, open-collector, etc.) and MPN fields. |
| `OHDSP_IC_Memory/OHDSP_IC_Memory.kicad_sym` | **New:** MT40A1G16TB-062E (DDR4 x16, 96 balls; the pin map was taken from EV1 and grouped address/command, DQ and power). |
| `OHDSP_IC_MCUs/OHDSP_IC_MCUs.kicad_sym` | STM32MP257FAI3 (yours; review below). |
| `Footprints/OHDSP-V1-Footprints.pretty` | All 192 V1 footprints converted with `kicad-cli fp upgrade`. |
| `Footprints/OHDSP-ICs-Semis.pretty` | TFBGA436 (yours), plus **ST_VQFN-56-1EP_6.5x6.5mm_P0.4mm** (STPMIC25) and **ST_VFQFPN-8-1EP_4x4mm_P0.8mm** (ST1S40), both extracted from ST's EV1 production PCB, plus **Micron_FBGA-96_7.5x13mm_P0.8mm** (DDR4, from EV1 U29). The extracted footprints now have F.CrtYd courtyards. |
| `Footprints/OHDSP-Passives.pretty` | 0201–1206 R/C, Kemet B tantalum, 8 × 10.5 electrolytic, 1812 fuse and 0603 LED copied from KiCad 10 stock; Murata DFE201610E / DFE252012F and Würth WE-LQS 5040 inductors extracted from EV1. |

Notes:

- The V1 LED, Schottky and polarised-cap symbols use pin 1 = anode/+, which matches the V1 footprints (`SMD-0603-LED`, `DIODE-SMA/SMB`). Do not pair the V1 LED symbol with KiCad's stock `LED_0603_1608Metric`, which has pad 1 = cathode.
- The STPMIC25 footprint keeps ST's eight unnumbered corner anchor pads and a 4.7 mm exposed pad with 100 % paste. Consider splitting the EP paste into windows before ordering a stencil.
- More parts will be added the same way as each sheet is drawn: RTL8211F, USB-A/C, RJ45, microSD and the clock buffer.

### Library review (done 2026-12-11)

### `OHDSP_IC_MCUs:STM32MP257FAI3` symbol

- ✅ 436 pins, no duplicates, every pin maps to a footprint pad.
- ✅ The ball → signal map matches **both** ST's EV1 board (MB1936) and ST's open pin database: 0 mismatches.
- ⚠ All pins are typed `passive`, so ERC cannot catch unpowered or shorted supply pins. Suggest setting VDD*/VSS to `power_in` and NRST to `input`. This is optional but useful.
- ⚠ Naming differs slightly from ST's datasheet (cosmetic only): `DSI_*` vs `DSIHOST_*`, `VREFP/VREFN` vs `VREF+/VREF-`, `DNC` vs `DNU` (U16), `PWR_CPUON` vs `PWR_CPU_ON`.
- ⚠ The `Datasheet` field is empty.
- ℹ Units 1, 2, 3 and 10 have an empty De Morgan body style. This is harmless.

### `OHDSP-ICs-Semis:TFBGA436_STM` footprint

- ✅ Ball positions (22 × 22 grid, 0.8 mm pitch, 48 depopulated) match the EV1 PCB footprint exactly.
- ⚠ Pad diameter is 0.32 mm with no mask margin set. ST's EV1 uses a 0.30 mm pad with 0.05 mm mask expansion (NSMD). Either works; consider matching ST.
- ⚠ The row/column index text (`A`, `AB`, `1`, `22`) is on **B.SilkS**, so it would print on the underside. Move it to F.SilkS or F.Fab.
- ⚠ The courtyard is only 0.26 mm outside the body; IPC suggests 0.5 mm for BGAs.
- ⚠ No 3D model.

### Project fixes applied

- `fp-lib-table` pointed to an absolute OneDrive path, and `sym-lib-table` pointed to a `KiCad-Libs` folder and an `OHDSPPwr-Lib` library that don't exist. Both tables now use `${KIPRJMOD}/../../../kicad-libs-v10/...` only (see §7).
- ERC: Power, DDR and Headers sheets have 0 violations. The remaining items are the MPU pins still unwired on the root sheet (358) and 22 global labels whose MPU end is not wired yet. These clear when the MPU GPIO/power sheets are drawn.
- Still to do: the PCB is set to 2 copper layers and must be changed to 6.
