# 10 x 10 cm trial

2026-12-22. A feasibility study, **not a board file**. The 150 x 100 mm layout is unchanged.

![Floorplans](PCB-10x10-Trial.png)

The MPU, DDR4, PMIC and eMMC were kept exactly as routed on the 150 x 100 mm board and moved as one block. Everything else was packed around them with real part outlines, with boxed I2S headers (28 x 8.6 mm), four M3 holes, all four external connectors on one edge and clear space for a Pi HAT.

| What is on the rear | Headers that fit, 1.5 mm between blocks, all on board edges | To drop |
|---|---|---|
| M.2 only (plan A) | 2 SPI, 2 I2C, 3 I2S | 2 SPI and 2 I2C |
| M.2, supplies, clocks and microSD allowed (plan B) | 3 SPI, 3 I2C, 3 I2S | 1 SPI and 1 I2C |
| As plan B, headers also allowed away from the edges | all 11 | none, but ribbons cross the board; not tested for routing |

- One more header than plan A was tried three ways: an extra SPI, an extra I2C, and an extra SPI and I2C in place of one I2S. None fitted at 1.5 mm. This is an automatic search (14 starts each), so a careful hand layout might still squeeze one in.

## Routing test

The router was run on the real pads in these positions, with 27 (A) and 32 (B) small parts moved to the rear.

| Plan | Connections left open | Run |
|---|---|---|
| A | 9 | about 15 minutes in two runs |
| B | about 60 | one run of about 7 minutes |

Plan A's open items: CTRL_MUTE, ETH1_RXD2, one PCIe transmit line, SDMMC1_D3, and five supply or ground connections beside the PMIC.

**Limits of this test.** USB, PCIe and Ethernet pairs were routed as ordinary single tracks. Supply areas, voltage drop, header impedance, KiCad's rule check and heat were not looked at. The nine open items may close with small part moves, but pairs and supplies still need space, so plan A is promising rather than proven.

Scripts and both floorplans: `tools/kicad-pcb/trial-10x10/`.
