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
| Header resets | GPIO | I2S_H1/H2/H3_RSTn on PG14, PG15, PI6 |
| Audio clock in | AUDIOCLK | PF13 / L4 |
| SPDIF in | SPDIFRX_IN0 | PI10 / G16 |
| Control headers | 4 × SPI + 4 × I2C | see §4a (replaces the single I2C1/SPI4 control header of the first pass) |
| Console | USART2 TX / RX | PA4, PA8 (EV1) |
| PMIC | I2C7 SCL / SDA | PD15, PD14 (EV1) |
| Ethernet | ETH1 RGMII + MDIO, PHY reset, PHY interrupt | as EV1 PCB: TX_CTL PA13, GTX_CLK PC0, TXD0–3 PA15/PC1/PH10/PH11, RX_CTL PA11, RX_CLK PA14, RXD0–3 PF1/PC2/PH12/PH13, CLK125 PH9, ETH1_CLK PF3, MDC PF0, MDIO PF2, PHY_INTn PA12, PHY_RSTn PJ9 |
| SD card | SDMMC1 | PE0–PE5 (VDDIO1, switchable 3.3/1.8 V) |
| eMMC | SDMMC2 | PE6–PE15 (VDDIO2) |
| SD card detect | GPIO | SD_DETECTn on PD12 (EV1 used PD9, now H1 SD0) |
| PMIC interrupt / wake | GPIO | PMIC_INTn PA0, WAKEUPn PC13 (EV1) |
| USB | GPIO | USB_VBUS_SENSE PF10 (EV1), USBH_PWR_EN PJ3, USBH_OCn PJ4 |
| Master-clock select | GPIO | MCLK_SEL PI4 (22.5792 / 24.576 MHz) |
| LEDs / button | GPIO | LED_STATUS PJ0, LED_USER PJ1, USER_BTNn PJ2 |
| H1 clock-link option | SAI4_SCK_A / SAI4_FS_A | PK2 / PK4 (0 Ω to H1 BCLK/LRCLK, DNP) |
| H2 clock-link option | SAI3_SCK_B / SAI3_FS_B | PC8 / PC4 (0 Ω to H2 BCLK/LRCLK, DNP) |
| H3 slave clocks | I2S1_CK / I2S1_WS | PD11 / PD2 (0 Ω to H3 BCLK/LRCLK, fitted) |
| M.2 PCIe sideband | PCIE_CLKREQN AF / GPIO | CLKREQn PA7 (AF), PERSTn PJ8, WAKEn PH5, W_DISABLE1n PJ14, W_DISABLE2n PJ5, M2_PWR_EN PH3 (Wi-Fi buck enable) |
| M.2 Bluetooth UART | UART8 TX / RX / RTS / CTS | PI11 / PF11 / PF9 / PB12 |
| eMMC reset | GPIO (open-drain) | EMMC_RSTn PI8, pulled to +1V8 on the Storage sheet |
| Pi header | I2C8 / USART1 / SPI8 / TIM3 / TIM10 / GPIO | see §4g (24 pins) |

**Drawn in `KiCad-Project/MPU_GPIO.kicad_sch` (2026-12-11).** `tools/kicad-gen/gpio_alloc.py` is the single source of this table: 148 pins, each alternate function checked against ST's pin data, no duplicates. Every allocated pin has a global label; unused pins have no-connect flags.

Bank supplies: VDD, VDDIO3 (port D) and VDDIO4 (port B) are on VDDIO = 3.3 V; VDDIO1 (PE0–5) is VDDIO_SDCARD; VDDIO2 (PE6–15) is 1.8 V for eMMC.

**24 GPIO free:** PB4 PB14 PC3 PC5 PC9 PC10 PD0 PD5 PD6 PD7 PD13 PF4 PF5 PF6 PF8 PF15 PG1 PH4 PH8 PI9 PI14 PZ0 PZ1 PZ9.

QSPI NOR is dropped; boot is from SD or eMMC. This frees PD0–PD7. EV1's ETH2/ETH3, display, camera and FDCAN are not used.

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

## 4c. MPU power – `KiCad-Project/MPU_Power.kicad_sch` (added 2026-12-11)

U1 unit 7 (all 109 supply and ground balls) moved here from the root sheet. Every ball is on the same rail as EV1's U27; an exported-netlist check found 0 mismatches.

| MPU supply | Rail |
|---|---|
| VDDCPU (7), VDDCORE (7), VDDGPU (6) | VDDCPU, VDDCORE, VDDGPU (PMIC BUCK1–3) |
| VDDDSI, VDDLVDS, VDDCSI | VDDCORE (unused PHYs, powered as on EV1) |
| VDD (6), VDDIO3, VDDIO4 | VDDIO |
| VDDIO1 | VDDIO_SDCARD (SDMMC1, 3.3/1.8 V switchable) |
| VDDIO2 | +1V8 (SDMMC2 eMMC bank) |
| VDDQDDR (8) | VDD_DDR |
| VDDA18 USB/COMBOPHY/DSI/LVDS/CSI/DDR/PLL1-3 | +1V8 |
| VDDA18AON | VDDA1V8_AON |
| VDDA18ADC | +1V8 via R401 0R (2.2 µF + 100 nF) |
| VREF+ / VREF- | +1V8 via R402 0R (1 µF + 100 nF) / GND |
| VDD33USB, VDD33UCPD | VDD3V3_USB via R403 0R (100 nF) |
| VDDCOMBOPHY, VDDCOMBOPHYTX, VDDPCIECLK | VDDCORE via R404 0R 0603 (3 × 100 nF). Still needed for USB3DR even in HS-only mode. |
| V08CAP | 4.7 µF only |
| VBAT | BAT54C diode-OR: VDDIO via R405 0R, and an optional coin cell or supercap on J401 (DNP) via 20 Ω / 2.2 µF, as EV1 CN12 |

- **Decoupling (EV1 Power_MPU set, 0201):**
  - VDDCPU: 7 × 1 µF.
  - VDDCORE: 6 × 1 µF + 3 × 100 nF.
  - VDDGPU: 6 × 1 µF.
  - VDDIO: 5 × 1 µF + 2 × 100 nF.
  - VDD_DDR: 8 × 1 µF.
  - +1V8: 8 × 100 nF.
  - VDDA1V8_AON and VDDIO_SDCARD: 1 × 100 nF each.
  - Place these on the underside, under the BGA.
- **New library parts:** `OHDSP_Discretes:BAT54C` (from KiCad 10 stock; pins 1/2 anodes, 3 common cathode) and `OHDSP-ICs-Semis:SOT-23-3`.

## 4d. MPU system – `KiCad-Project/MPU_System.kicad_sch` (added 2026-12-11)

U1 unit 10 moved here from the root sheet. The circuits copy EV1's `MP257_18x18` and `Peripherals` sheets.

- **HSE 40 MHz (X501):** a 1.8 V SPXO, NDK NZ1612SH (1.6 × 1.2 mm), feeding OSC_IN (HSE_IN).
  - VDD comes from VDDA1V8_AON through 10 Ω, with 10 nF decoupling.
  - EN is pulled to PWR_ON through 10 k, so the oscillator runs only while the PMIC has the MPU powered.
  - OSC_OUT goes to GND through 1 k.
  - EV1's pads also take a 4-pad crystal. That option (R503 0 Ω plus C501/C502 6.8 pF) is drawn DNP.
  - The NDK MPN carries an ST-specific suffix. Check its availability, or use any 1.8 V CMOS 40 MHz SPXO in the same 1.6 × 1.2 mm 4-pad package.
- **LSE 32.768 kHz (X502):** NX2012SA crystal with 2 × 6.8 pF, and 0 Ω in series on OSC32_OUT, as EV1.
- **Reset and PMIC control:**
  - NRST has SW502 (tact switch), 10 nF, and a link to the debug header.
  - NRSTC1MS has 10 k to VDDIO and 10 k to PWR_CPU_ON.
  - PWR_ON, PWR_CPU_ON, NRST and NRSTC1MS now join the Power sheet's 0 Ω links to the STPMIC25.
  - PDR_ON is tied to VDDA1V8_AON.
  - PWR_LP and NJTRST go to test points TP501 and TP502.
- **Boot:** SW501, a 4-way DIP switch (Grayhill 76SB04ST footprint-compatible), pulls BOOT0–3 to VDDIO through 1 k when ON. They are low when OFF (internal pull-downs).
  - Take the switch settings for SD, eMMC and USB/UART (DFU) boot from RM0457's boot table and copy them onto the silkscreen.
- **Debug:** J501, the ARM Cortex 10-pin SWD/JTAG header (1.27 mm SMD, Samtec FTSH-105).
  - Pinout: 1 VDDIO, 2 SWDIO/TMS, 4 SWCLK/TCK, 6 SWO/TDO, 8 TDI, 10 NRST; 3/5/9 GND.
  - Pin 7 is left as the key (NC). EV1 tied it to SWCLK.
- **Console:** J502, 3-pin 2.54 mm: 1 GND, 2 USART2_TX (PA4, from MPU), 3 USART2_RX (PA8, to MPU), with a 10 k pull-up on RX. EV1 routes this UART to its on-board ST-LINK instead.
- **New library parts:**
  - `OHDSP_Discretes:SW_DIP_x04` (KiCad stock).
  - Footprints `Oscillator_NDK_NZ1612SH_1.6x1.2mm` and `Crystal_NDK_NX2012SA_2.0x1.2mm`, extracted from the EV1 PCB.
  - New footprint library `OHDSP-Electromech.pretty` (KiCad stock copies): the 2×5 1.27 mm SMD header and the 4-way DIP switch.
  - The V1 `XTAL-OSC-4PIN` symbol already matches the NZ1612SH pinout (1 EN, 2 GND, 3 OUT, 4 VDD).

## 4e. Storage – `KiCad-Project/Storage.kicad_sch` (added 2026-12-11)

- **microSD (J601, Hirose DM3AT push-push) on SDMMC1**, copied from EV1's `SDcard_eMMC` sheet:
  - VDD_SDCARD (PMIC LDO7) for the card, VDDIO_SDCARD (LDO8, 1.8/3.3 V for UHS-I) for the I/O bank and pull-ups.
  - 47 k pull-ups on CMD and DAT0–3 (R601–R605); 22 Ω series on CLK at the MPU end (R606) plus EV1's 10 k on the card side (R607).
  - Card detect: the socket switch closes to GND with a card in, so SD_DETECTn (PD12) is low when a card is present. R608 is 0 Ω, R609 is a 47 k pull-up to VDDIO.
  - ESD: two TPD4E05U06 arrays (U601/U602) at the socket, used instead of EV1's HSP053-4M5 because KiCad stock has the symbol and footprint.
- **eMMC (U603, JEDEC 153-ball 11.5 × 13 mm) on SDMMC2, 8-bit:**
  - VCC = VDD_EMMC (PMIC LDO2, 3.3 V); VCCQ = +1V8, which matches the VDDIO2 bank.
  - 10 k on CMD, 47 k on DAT0–7, 22 Ω on CLK (R610), 1 µF on VDDi (C610).
  - RST_n has a 10 k pull-up to +1V8 (R621) and a 0 Ω link (R620) from EMMC_RSTn on PI8. PI8 is on a 3.3 V bank, so **configure it open-drain**.
  - DS (HS400 strobe) is left open: SDMMC2 runs up to HS200.
  - The symbol has the functional balls only and must be checked against the chosen part. Suggested parts: Micron MTFC8GAKAJCN-4M IT or Kingston EMMC08G-MV28.
- Boot from either device is set with the BOOT[3:0] DIP switch (the table from RM0457 is still to be added).

## 4f. PCIe → M.2 Key E Wi-Fi / BT – `KiCad-Project/PCIe_M2.kicad_sch` (added 2026-12-11)

- **Is it usable?** Yes. The STM32MP257F COMBOPHY is shared between USB3 SuperSpeed and PCIe Gen2 x1. USB3DR runs USB 2.0 only here (it is the peripheral port), so the COMBOPHY is free for PCIe. EV1 uses the same lane for its Mini-PCIe slot.
- **U1 unit 5 is on this sheet.** Its USB2 PHY pins (USBH_DP/DM, USB3DR_DP/DM, UCPD1_CC1/2) go out on global labels for the USB sheet. The 200 Ω 1 % bias resistors (R701–R703, as EV1) are here too.
- **Lanes:**
  - Host TX goes to M.2 PETp0/PETn0 (pins 35/37) through 100 nF 0201 caps (C701/C702).
  - M.2 PERp0/PERn0 (pins 41/43) go straight to COMBOPHY_RX1. The card has the RX caps.
  - This convention is the same as EV1's Mini-PCIe slot.
- **100 MHz refclk, as EV1 U33:**
  - DSC557-0344FI0 (U702): OUT0 → MPU PCIE_CLKIN with 49.9 Ω terminations, OUT1 → M.2 REFCLK.
  - Option B uses the MPU's own PCIE_CLKOUT: fit R712–R715, which are DNP.
  - ⚠ Check whether the 49.9 Ω parts suit the DSC557 output type (HCSL or LP-HCSL).
  - OE is pulled high (always on). EV1 gates OE from CLKREQ# through an Si1062X FET; that is not needed here.
- **Sideband pins:**
  - CLKREQ# on PA7 (PCIE_CLKREQN alternate function), with a 10 k pull-up.
  - PERST# on PJ8, with a 10 k pull-down so the card stays in reset until Linux releases it.
  - PEWAKE# on PH5, with a 10 k pull-up.
  - W_DISABLE1#/2# on PJ14/PJ5, with 10 k pull-ups so the radios are on by default.
- **Bluetooth:**
  - BT uses UART8 (PI11/PF11/PF9/PB12), because USBH_HS already feeds the USB-A port.
  - Fitted 0 Ω links R723–R726 assume module-referenced names (card UART_TXD → MPU RX). R727–R730 (DNP) cross the links over if a card names its pins the other way.
  - Cards that only do BT over USB get Wi-Fi only.
- **Unused M.2 pins:** USB, SDIO, PCM, LED, COEX, I2C and the second lane are left unconnected. SUSCLK has a DNP placeholder (R722).
- **Power:**
  - +3V3_M2 is its own 3 A buck (U1301 on the Power_3V3 sheet, §5a), switched by M2_PWR_EN (PH3). It is off at reset, so Linux can power-cycle the card.
  - 2 × 22 µF and 2 × 100 nF sit at the socket.
  - The card's sideband pull-ups (CLKREQ#, PEWAKE#, W_DISABLE#) go to +3V3_M2, so nothing back-feeds the card while it is off.
  - The DSC557 refclk runs from +3V3_AUX.
- **Mechanical:**
  - ⚠ The M.2 socket (TE 2199230-4 or similar) and its 2230 standoff need a vendor footprint. The symbol's footprint field is still empty.
  - A 2230 card needs about 22 × 36 mm of board, plus an antenna cable route to the board edge.
- Suitable cards are PCIe Wi-Fi with mainline Linux drivers, e.g. Intel AX210 (BT over USB only, so Wi-Fi only here) or NXP 88W8997 / AW-CM276 modules (PCIe + UART BT).

## 4g. Raspberry Pi 40-pin header – `KiCad-Project/Pi_Header.kicad_sch` (added 2026-12-11)

J1101 is a 2 × 20 2.54 mm header with the Raspberry Pi pinout and 3.3 V logic. Pi functions map to these pins:

| Pi pin (BCM) | Function | STM32MP257F pin |
|---|---|---|
| 3 / 5 (GPIO2/3) | I2C SDA / SCL, 1K8 pull-ups | PZ3 / PZ4 (I2C8) |
| 27 / 28 (GPIO0/1) | ID EEPROM SDA / SCL, 3K9 pull-ups | PI2 / PI3 (GPIO, Linux i2c-gpio) |
| 8 / 10 (GPIO14/15) | UART TX / RX | PK5 / PK7 (USART1) |
| 19 / 21 / 23 / 24 / 26 (GPIO10/9/11/8/7) | SPI0 MOSI / MISO / SCLK / CE0 / CE1 | PZ7 / PZ8 / PZ5 / PZ6 (SPI8) / PZ2 (GPIO chip-select) |
| 32 / 33 (GPIO12/13) | PWM0 / PWM1 | PI7 (TIM3_CH2) / PB9 (TIM10_CH1) |
| 7 (GPIO4) | GPCLK0 | PF14 (TIM3_CH4) |
| 12 / 35 / 40 / 38 (GPIO18/19/21/20) | PCM CLK / FS / DOUT / DIN | 0 Ω links R1107–R1110 to H3_BCLK / H3_LRCLK / H3_SD0 / H3_SD2 (fitted) |
| 29, 31, 36, 11, 15, 16, 18, 22, 37, 13 (GPIO5, 6, 16, 17, 22, 23, 24, 25, 26, 27) | GPIO | PI12, PI13, PI15, PK0, PH7, PK3, PK6, PJ6, PJ7, PK1 |
| 2 / 4, 1 / 17 | 5 V, 3.3 V | +5V / +3V3 through 0805 0 Ω links R1101 / R1102 |

- The PCM pins share H3's bus, so a Pi DAC HAT works out of the box. Remove R1107–R1110 if H3 and the Pi header are used by different boards.
- SPI1 (GPIO16–21) is not available.
- GPIOZ runs from VDD (3.3 V), the same as the other banks.
- The 3.3 V header pins come from +3V3_AUX (U1302, 3 A shared with the Ethernet PHY and audio clocks), so HATs can draw about 1 A.
- ⚠ Board area: the header is 51 × 5 mm.

## 4h. Ethernet – `KiCad-Project/Ethernet.kicad_sch` (added 2026-12-11, A2 sheet)

This is EV1's `Ethernet1` circuit, taken from the PCB pad nets because the schematic conversion lost them:
- RTL8211F-CG (U801) and a 48F-01GYDXNL magjack (J801). Both footprints were extracted from the EV1 PCB.
- 22 Ω series resistors on all RGMII lines, 1K5 pull-ups on MDC/MDIO/INTB, a 10 k pull-up on PHYRSTB (PJ9).
- CLKOUT → 22 Ω + 0 Ω → ETH1_CLK125 (PH9).
- 25 MHz: crystal X801 fitted. To clock the PHY from ETH1_CLK (PF3) instead, fit R821 and remove the crystal.
- Straps (Realtek names):
  - PHYAD[2:0] = 001: RXD3 up, RXC and RXCTL down.
  - PLLOFF = 0: RXD2 down.
  - TXDLY = RXDLY = 1: RXD1 and RXD0 up.
  - Each strap has both an up and a down footprint; the unused one is DNP.
  - LED0 up / LED1 down sets CFG_LDO for 3.3 V RGMII I/O, as on EV1. LED2 drives a green status LED.
- Supplies:
  - 3.3 V comes from +3V3_AUX through BLM18EG101 ferrites.
  - 1.0 V comes from the PHY's own switching regulator (REG_OUT → 4.7 µH), then 0 Ω links to AVDD10 and DVDD10.
  - Decoupling is copied from EV1.
- ⚠ EV1's data has no fit/DNP information, so the strap choices come from Realtek's strap table.

## 4i. Audio – `KiCad-Project/Audio.kicad_sch` (added 2026-12-11)

- **Headers:** J901–J903 are the V2 2 × 8 I2S headers from §3, using footprint `CONN_DIL_2X08` until a boxed version exists.
  - Every clock net uses the 0 Ω junction scheme from §3. Fitted links match the default table there.
  - 33 Ω on every clock and data line; 10 k pull-ups on the /RST lines.
- **Master clocks:**
  - X901 (22.5792 MHz) and X902 (24.576 MHz) are 3.3 V tri-state oscillators. MCLK_SEL (PI4) enables one directly and the other through an NC7SZU04 inverter (U901), with a 10 k pull-down that selects 22.5792 MHz at reset.
  - Both outputs join MCLK_MUX through 33 Ω resistors and feed the NB3L553 fan-out (U902).
  - U902 outputs: Q0 → AUDIOCLK (PF13, SAI kernel clock); Q1–Q3 → H1–H3 MCLK links.
  - ⚠ The oscillators must have a true tri-state OE pin, not standby-only.
- **Supply:** the oscillators, inverter, fan-out buffer and SPDIF receiver run from +3V3_AUX.
- **SPDIF:** a 3.3 V TOSLINK receiver (U903, V1 footprint `IC_SPDIF_OPTO`) → 33 Ω → SPDIFRX_IN0 (PI10).
- **Library fix:** the V1 symbol `IC-LOGIC-NC7SZU04M5X` had output Y typed as an input. It is now an output.

## 4j. USB, LEDs, button – `KiCad-Project/USB_UI.kicad_sch` (added 2026-12-11)

- **USB-A host (J1001):** USBH_HS through a TPS2051C 0.5 A switch.
  - EN on USBH_PWR_EN (PJ3) with a 100 k pull-down; /FLT on USBH_OCn (PJ4) with a 10 k pull-up.
  - 100 µF + 100 nF on VBUS, USBLC6-2SC6 ESD.
- **USB-C device (J1002, GCT USB4110):** USB3DR, USB 2.0 lines only.
  - 5.1 kΩ Rd on CC1/CC2. 0 Ω links to the MPU's UCPD1_CC pins are DNP.
  - VBUS is sensed through 56 k / 100 k on USB_VBUS_SENSE (PF10). It does **not** power the board.
  - USBLC6-2SC6 ESD.
- **LEDs and button:** LED_STATUS (PJ0, green) and LED_USER (PJ1, blue) through 1 k. USER_BTNn (PJ2) has a 10 k pull-up and 100 nF.

## 4k. Unused video PHYs – `KiCad-Project/MPU_Video_Unused.kicad_sch` (added 2026-12-11)

U1 units 4 (DSI), 8 (LVDS) and 9 (CSI) are on this sheet:
- All lanes are no-connects.
- DSI_REXT and CSI_REXT keep EV1's 200 Ω 1 % to GND.
- Their supply balls stay on MPU_Power, wired as on EV1.
- The root sheet now holds only sheet symbols (A3, 13 sheets).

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

## 5a. Dedicated 3.3 V supplies – `KiCad-Project/Power_3V3.kicad_sch` (added 2026-12-12)

PMIC BUCK7 (+3V3) and the 5 V buck are shared with the MPU and PMIC. The Wi-Fi card (1–2 A peaks) and Pi HATs therefore get two dedicated ST1S40 bucks, fed from VIN_DC:

| Buck | Rail | Loads | Enable |
|---|---|---|---|
| U1301 | +3V3_M2 | M.2 Wi-Fi card and its sideband pull-ups | M2_PWR_EN (PH3) through 1 k, with a 100 k pull-down: off at reset. R1307 (DNP) ties it to VDDIO instead. |
| U1302 | +3V3_AUX | Ethernet PHY, audio oscillators/buffer/SPDIF, PCIe refclk, Pi header 3.3 V pins | Follows VDDIO (10 k / 100 nF / 100 k), so it turns on after the PMIC brings up MPU I/O and off with it. Nothing back-powers the MPU pins. |

- **Circuit:** V1 CoreOne's 3.3 V ST1S40 (36 k / 11k5 → 3.30 V), built from the board's existing 5 V-buck parts:
  - ST1S40IPUR (LCSC C2688660), 3.3 µH Würth WE-LQS 5040, 2 × 47 µF out, 2 × 10 µF 25 V + 100 nF in.
  - The 100 pF feed-forward cap is DNP, as on V1.
  - V1 used the SOIC-8 ST1S40IDR. This board uses the DFN version already in the library.
- **Input:** VIN_DC through R13x1 (fitted). If the board runs from 5 V only (JP101 set to external 5 V), fit R13x2 from +5V instead.
- **BUCK7 (+3V3)** now has no loads. It could be disabled or re-purposed in the STPMIC25 NVM.
- **VIN budget:**
  - Worst case is about 15 W (5 V buck) + 6.6 W (Wi-Fi) + 4 W (aux), roughly 28 W at the input.
  - ⚠ That is over 2 A below about 12 V. Use a 12 V adapter, or change F101 to a 3 A-hold PTC for 7–9 V inputs.
  - ⚠ D101 (B340A, 3 A) is also close to its limit at low input voltage.

## 5b. Schematic drawing style (2026-12-12)

The generated sheets are drawn by `tools/kicad-gen/neat.py`. Passives sit next to the pins they serve and are joined by real wires. Net labels appear only where a net leaves its cluster or the sheet. GND pins share one bus and one symbol, rails point up and GND points down, as on the V1 CoreOne sheets. Paper sizes: Power, MPU_Power and Ethernet A2; all others A3. Regenerating a sheet overwrites hand edits.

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
| `OHDSP_IC_Memory/OHDSP_IC_Memory.kicad_sym` | **New:** MT40A1G16TB-062E (DDR4 x16, 96 balls; the pin map was taken from EV1 and grouped address/command, DQ and power) and eMMC_JEDEC_153 (generated from the JEDEC ball map). |
| `OHDSP_IC_Interface/OHDSP_IC_Interface.kicad_sym` | **New:** RTL8211F-CG (generated; footprint extracted from EV1 U39). |
| `OHDSP_IC_Clock/OHDSP_IC_Clock.kicad_sym` | **New:** DSC557-0344FI0 100 MHz PCIe clock generator (footprint extracted from EV1 U33). |
| `OHDSP_Connectors/OHDSP_Connectors.kicad_sym` | **New:** Micro_SD_Card_Det_Hirose_DM3AT, Bus_M.2_Socket_E, USB_A, USB_C_Receptacle_USB2.0_16P (KiCad stock, flattened); RJ45_Magjack_48F-01GYDXNL (generated). |
| `OHDSP_Discretes/OHDSP_Discretes.kicad_sym` | **New:** BAT54C (SOT-23-3), SW_DIP_x04, TPD4E05U06DQA, USBLC6-2SC6, TPS2051CDBV, Crystal_GND24 (all KiCad stock). Rebuilt by `tools/kicad-gen/stocklibs.py`. |
| `OHDSP_IC_MCUs/OHDSP_IC_MCUs.kicad_sym` | STM32MP257FAI3 (yours; review below). |
| `Footprints/OHDSP-Electromech.pretty` | **New:** connectors and switches copied from KiCad 10 stock (2×5 1.27 mm SMD header, 4-way DIP switch, Hirose DM3AT microSD, Würth USB-A, GCT USB4110 and USB4105 USB-C) plus the 48F-01GYDXNL magjack extracted from EV1. |
| `Footprints/OHDSP-V1-Footprints.pretty` | All 192 V1 footprints converted with `kicad-cli fp upgrade`. |
| `Footprints/OHDSP-ICs-Semis.pretty` | TFBGA436 (yours), plus **ST_VQFN-56-1EP_6.5x6.5mm_P0.4mm** (STPMIC25) and **ST_VFQFPN-8-1EP_4x4mm_P0.8mm** (ST1S40), both extracted from ST's EV1 production PCB, plus **Micron_FBGA-96_7.5x13mm_P0.8mm** (DDR4, from EV1 U29), **Microchip_DSC557_QFN-14_3.2x2.5mm** (from EV1 U33), **Realtek_QFN-40-1EP_5x5mm_P0.4mm** (from EV1 U39), and the KiCad stock LFBGA-153 (eMMC), USON-10 (TPD4E05U06), SOT-23-3/5/6. The extracted footprints now have F.CrtYd courtyards. |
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
- ERC: the whole project (13 sheets) reports **0 errors and 0 warnings** (`kicad-cli sch erc --severity-all`). Every sheet's exported netlist also matches its generator's connection list: no split or merged nets.
- Still to do: the PCB is set to 2 copper layers and must be changed to 6.
