# Streamer STM32MP257F – connectors, switches and jumpers

Taken from the schematic netlist on 2026-12-12 (main 83ed8b7 / branch dcc68ba). Where a pin goes through a series part, the table shows the part and the net beyond it. If you edit the schematics by hand, check this file against the netlist again.

All logic is 3.3 V unless stated. GPIO pins are listed in `Design-Notes.md` §4 and in `tools/kicad-gen/gpio_alloc.py`.

## Power

### J101 – main DC input (Power sheet)
2-way screw terminal, 5.08 mm (`CONN-SCREW-2WAY-5mm-5.08mm`). Accepts 7–18 V. A 12 V adapter is recommended; see `Design-Notes.md` §5a for the VIN budget.

| Pin | Net |
|---|---|
| 1 | VIN → F101 PTC (2 A hold) → D101 B340A → VIN_DC |
| 2 | GND |

### J102 – alternative 5 V input (Power sheet)
2-way screw terminal, 5.08 mm.

| Pin | Net |
|---|---|
| 1 | 5V_EXT |
| 2 | GND |

### JP101 – 5 V source select (Power sheet)
3-pin 2.54 mm header (`CONN_SIL_3`). Fit one jumper.

| Pin | Net |
|---|---|
| 1 | 5V_EXT (from J102) |
| 2 | +5V (board 5 V rail) |
| 3 | 5V_BUCK (on-board buck) |

Use 1–2 for an external 5 V supply, or 2–3 for the on-board buck.

### J401 – RTC backup cell (MPU_Power sheet)
2-pin 2.54 mm (`CONN_SIL_2`).

| Pin | Net |
|---|---|
| 1 | VBAT_IN (diode-OR into VBAT) |
| 2 | GND |

## Debug and control

### J501 – SWD/JTAG (MPU_System sheet)
2×5 1.27 mm SMD (Cortex Debug, `PinHeader_2x05_P1.27mm_Vertical_SMD`).

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | VDDIO (3.3 V reference) | 2 | JTMS_SWDIO |
| 3 | GND | 4 | JTCK_SWCLK |
| 5 | GND | 6 | JTDO_SWO |
| 7 | not connected (key) | 8 | JTDI |
| 9 | GND | 10 | NRST |

### J502 – Linux console (MPU_System sheet)
3-pin 2.54 mm (`CONN_SIL_3`). Pin 2 is the board's TX.

| Pin | Net |
|---|---|
| 1 | GND |
| 2 | USART2_TX |
| 3 | USART2_RX |

### Switches

| Ref | Function | Footprint | Pins |
|---|---|---|---|
| SW101 | Power (PMIC PONKEY) | `SW_TACT_SMD` | 1 PONKEYn, 2 GND |
| SW502 | Reset | `SW_TACT_SMD` | 1 NRST, 2 GND |
| SW1001 | User button | `SW_TACT_SMD` | 1 USER_BTNn, 2 GND |
| SW501 | Boot mode, 4-way DIP | `SW_DIP_SPSTx04_Slide` | pins 8/7/6/5 = BOOT0/1/2/3; pins 1–4 go to R508–R511 (boot strap resistors) |

## Control headers (Headers sheet, V1 CoreOne pinout)

Boxed 2.54 mm headers. Odd pins are all GND.

### J301–J304 – SPI, 2×6 (`CONN_DIL_2X6_BOX_1MM`)

| Pin | Signal | Notes |
|---|---|---|
| 2 | MISO | through 33 Ω (R301/R303/R305/R307) |
| 4 | SCK | |
| 6 | MOSI | |
| 8 | NSS (CS) | |
| 10 | RST | per header, active low, 10 k pull-up |
| 12 | CTRL_MUTE | shared, PI0, 10 k pull-up (muted until Linux drives it) |

| Ref | Bus | SCK | MOSI | MISO | NSS | RST net |
|---|---|---|---|---|---|---|
| J301 | SPI2 | PB0 | PB2 | PB6 | PB3 | J301_RST (PG5) |
| J302 | SPI4 | PA6 | PA5 | PJ15 | PA9 | J302_RST (PG6) |
| J303 | SPI5 | PB15 | PG3 | PG4 | PC11 | J303_RST (PG7) |
| J304 | SPI7 | PB13 | PG11 | PA2 | PI1 | J304_RST (PG8) |

### J305–J308 – I2C, 2×4 (`CONN_DIL_2X4_BOX_1MM`)

| Pin | Signal |
|---|---|
| 2 | SDA (2.2 k pull-up to VDDIO) |
| 4 | SCL (2.2 k pull-up to VDDIO) |
| 6 | RST (per header) |
| 8 | CTRL_MUTE (shared) |

| Ref | Bus | SCL | SDA | RST net |
|---|---|---|---|---|
| J305 | I2C1 | PA3 | PJ10 | J305_RST (PG9) |
| J306 | I2C3 | PC12 | PG0 | J306_RST (PG10) |
| J307 | I2C4 | PC6 | PA1 | J307_RST (PG12) |
| J308 | I2C5 | PH6 | PH2 | J308_RST (PG13) |

## Audio (Audio sheet)

### J901 / J902 / J903 – I2S headers H1 / H2 / H3, 2×8
Footprint `CONN_DIL_2X08` for now; the boxed 2×8 footprint is TBD. Odd pins are all GND. Every clock and data line has a 33 Ω source resistor.

| Pin | Signal | H1 (J901) | H2 (J902) | H3 (J903) |
|---|---|---|---|---|
| 2 | MCLK | H1_MCLK | H2_MCLK | H3_MCLK |
| 4 | LRCLK | R915 → H1 LRCLK node | R929 → H2 LRCLK node | H3_LRCLK |
| 6 | BCLK | R918 → H1 BCLK node | R932 → H2 BCLK node | H3_BCLK |
| 8 | SD0 | R919 → SAI1_SD_A | R933 → SAI2_SD_A | H3_SD0 (I2S3 SDO, out) |
| 10 | SD1 | R920 → SAI1_SD_B | R934 → SAI2_SD_B | R948 → I2S1_SDO (out) |
| 12 | SD2 | R921 → SAI4_SD_A | R935 → SAI3_SD_A | H3_SD2 (I2S3 SDI, in) |
| 14 | SD3 | R922 → SAI4_SD_B | R936 → SAI3_SD_B | R950 → I2S1_SDI (in) |
| 16 | RSTn | I2S_H1_RSTn | I2S_H2_RSTn | I2S_H3_RSTn |

- RSTn is open-drain with a 10 k pull-up.
- The H1 and H2 LRCLK/BCLK nodes are joined to the SAI clock pins through 0 Ω links, which select the clock master. See the table in `Design-Notes.md` §3 "0 Ω clock-link options".
- H3 shares four lines with the Pi header PCM pins (see J1101).

### U903 – TOSLINK optical S/PDIF receiver (`IC_SPDIF_OPTO`)

| Pin | Net |
|---|---|
| 1 | SPDIF_VCC (filtered 3.3 V) |
| 2 | GND |
| 3 | Vout → R907 33 Ω → SPDIFRX_IN0 |

## Storage (Storage sheet)

### J601 – microSD, Hirose DM3AT-SF-PEJM5 (SDMMC1)

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | SDMMC1_D2 | 6 | GND |
| 2 | SDMMC1_D3 | 7 | SDMMC1_D0 |
| 3 | SDMMC1_CMD | 8 | SDMMC1_D1 |
| 4 | VDD_SDCARD | 9 | GND |
| 5 | SD_CLK | 10 | SD_DET (card detect) |
| SH | GND | | |

## Wireless (PCIe_M2 sheet)

### J701 – M.2 Key E 2230 socket (Wi-Fi / BT)
**The footprint is not assigned yet.** Powered from +3V3_M2 (U1301 on Power_3V3, enabled by M2_PWR_EN on PH3). Only the used pins are listed; all other pins have no-connect flags.

| Pin | Net | Pin | Net |
|---|---|---|---|
| 2, 4, 72, 74 | +3V3_M2 | 1, 7, 18, 33, 39, 45, 51, 57, 63, 69, 75 | GND |
| 35 / 37 | PCIE_TXP / PCIE_TXN | 41 / 43 | PCIE_RXP / PCIE_RXN |
| 47 / 49 | M2_REFCLK_P / M2_REFCLK_N (DSC557) | 50 | SUSCLK → R722 10 k → GND |
| 52 | PCIE_PERSTn (PJ8) | 53 | PCIE_CLKREQn (PA7) |
| 54 | M2_W_DISABLE2n (PJ5) | 55 | PCIE_WAKEn (PH5) |
| 56 | M2_W_DISABLE1n (PJ14) | | |
| 22 | UART_RXD → R724 0 Ω → M2_UART_TX, or R728 0 Ω → M2_UART_RX | 32 | M2_UART_TXD |
| 34 | UART_CTS → R725 0 Ω → M2_UART_RTS, or R729 0 Ω → M2_UART_CTS | 36 | M2_UART_RTS_P |

- UART8 (BT HCI) uses R723–R730 to select a straight or crossed connection. Fit one set only.
- USB, SDIO, PCM, I2C and LED pins on the socket are not used.

## Network (Ethernet sheet)

### J801 – RJ45 with magnetics, 48F-01GYDXNL
The RTL8211F PHY drives it at 1000BASE-T.

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 / 2 | MDI0_P / MDI0_N | 7 / 8 | MDI2_P / MDI2_N |
| 3 / 4 | MDI1_P / MDI1_N | 9 / 10 | MDI3_P / MDI3_N |
| 5, 6 | centre taps → C803 | 15, 16 | GND (shield) |
| 11 | LED1 anode → R839 510 Ω → ETH_DVDD33 | 12 | PHY_LED0 |
| 13 | PHY_LED1 | 14 | LED2 cathode → R840 510 Ω → GND |

## USB (USB_UI sheet)

### J1001 – USB-A host, Würth 614004134726
Power comes through a TPS2051C switch (USBH_PWR_EN, USBH_OCn), with USBLC6 ESD protection.

| Pin | Net |
|---|---|
| 1 | USBH_VBUS |
| 2 | USBH_DM |
| 3 | USBH_DP |
| 4, SH | GND |

### J1002 – USB-C device (USB 2.0), GCT USB4105
This port does not power the board. VBUS is only sensed, through a 56 k / 100 k divider. ESD protection is a USBLC6.

| Pin | Net |
|---|---|
| A4, A9, B4, B9 | USBC_VBUS |
| A6, B6 | USB3DR_DP |
| A7, B7 | USB3DR_DM |
| A5 | CC1: R1003 5.1 k → GND; R1005 0 Ω → UCPD1_CC1 |
| B5 | CC2: R1004 5.1 k → GND; R1006 0 Ω → UCPD1_CC2 |
| A8, B8 | SBU, not connected |
| A1, A12, B1, B12, SH | GND |

## Raspberry Pi 40-pin header (Pi_Header sheet)

### J1101 – 2×20 2.54 mm (`CONN_DIL_2X20`), standard Pi pinout

| Pin | Net (MPU pin) | Pin | Net (MPU pin) |
|---|---|---|---|
| 1 | PI_3V3 (R1102 0 Ω from +3V3_AUX) | 2 | PI_5V (R1101 0 Ω from +5V) |
| 3 | PI_SDA (I2C8 PZ3, 1.8 k pull-up) | 4 | PI_5V |
| 5 | PI_SCL (I2C8 PZ4, 1.8 k pull-up) | 6 | GND |
| 7 | PI_GPCLK0 (PF14) | 8 | PI_TXD (USART1 PK5) |
| 9 | GND | 10 | PI_RXD (USART1 PK7) |
| 11 | PI_GPIO17 (PK0) | 12 | PCM_CLK → R1107 0 Ω → H3_BCLK |
| 13 | PI_GPIO27 (PK1) | 14 | GND |
| 15 | PI_GPIO22 (PH7) | 16 | PI_GPIO23 (PK3) |
| 17 | PI_3V3 | 18 | PI_GPIO24 (PK6) |
| 19 | PI_MOSI (SPI8 PZ7) | 20 | GND |
| 21 | PI_MISO (SPI8 PZ8) | 22 | PI_GPIO25 (PJ6) |
| 23 | PI_SCLK (SPI8 PZ5) | 24 | PI_CE0 (PZ6) |
| 25 | GND | 26 | PI_CE1 (PZ2) |
| 27 | PI_ID_SD (PI2, 3.9 k pull-up) | 28 | PI_ID_SC (PI3, 3.9 k pull-up) |
| 29 | PI_GPIO5 (PI12) | 30 | GND |
| 31 | PI_GPIO6 (PI13) | 32 | PI_PWM0 (PI7) |
| 33 | PI_PWM1 (PB9) | 34 | GND |
| 35 | PCM_FS → R1108 0 Ω → H3_LRCLK | 36 | PI_GPIO16 (PI15) |
| 37 | PI_GPIO26 (PJ7) | 38 | PCM_DIN → R1110 0 Ω → H3_SD2 |
| 39 | GND | 40 | PCM_DOUT → R1109 0 Ω → H3_SD0 |

If H3 and the Pi header are used by different boards at the same time, remove R1107–R1110.
