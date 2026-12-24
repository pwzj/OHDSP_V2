# Tile DSP revision A – design notes

The design guide, with sources, is [../DEV-DSP-ECP5/Schematic-Design.md](../DEV-DSP-ECP5/Schematic-Design.md). This file records only what was decided while drawing.

| Date | Decision | Reason |
|---|---|---|
| 2026-12-23 | Supervisor TPS3839K33DBZR | 2.93 V falling threshold (2.857 V at worst), 200 ms delay, push-pull output |
| 2026-12-23 | Oscillators SiT8008BI-**22**-33E | "2" is the 3.2 × 2.5 mm size, which matches the footprint. "E" makes the output high-impedance when disabled |
| 2026-12-23 | FPGA decoupling in 0402 | easier to rework than 0201; fits under a 0.8 mm pitch BGA to be confirmed in the trial layout |
| 2026-12-23 | FB301 sits between link R392 and +2V5 | so `+2V5` means the filtered supply at the FPGA |
| 2026-12-23 | No ESD parts on the I2S headers | board-to-board cables inside a case; add them if cables leave it |
| 2026-12-23 | Four V1-style 2×5 I2S headers added, with a third clock buffer | Owner's request; V1 boards and cables plug straight in |
| 2026-12-23 | I2S resets from one FPGA pin through an SN74LVC244A, one output and 1 kΩ per header | On the shared line used before, one shorted or unpowered board held every converter in reset |
| 2026-12-23 | Pin 10 of the 2×5 headers selectable by resistor: reset (fitted) or GND | The V1 DSP-ADAU1452 has GND there. CoreOne-xCORE200 2.1 has a data line there, so never use the GND setting with it |
| 2026-12-23 | PCB: 100 × 100 mm, four layers | Everything fits and routes, so 150 × 100 mm is not needed |
| 2026-12-23 | FPGA pins chosen by the layout, inside their banks | Straight-line crossings fell from 321 to about 90; before that the memory and headers did not route |
| 2026-12-23 | J1003 (expansion) sits inside the board, not at an edge | It is next to its FPGA pins and frees the bottom edge |
