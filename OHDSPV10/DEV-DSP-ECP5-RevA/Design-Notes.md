# Tile DSP revision A – design notes

The design guide, with sources, is [../DEV-DSP-ECP5/Schematic-Design.md](../DEV-DSP-ECP5/Schematic-Design.md). This file records only what was decided while drawing.

| Date | Decision | Reason |
|---|---|---|
| 2026-12-23 | Supervisor TPS3839K33DBZR | 2.93 V falling threshold (2.857 V at worst), 200 ms delay, push-pull output |
| 2026-12-23 | Oscillators SiT8008BI-**22**-33E | "2" is the 3.2 × 2.5 mm size, which matches the footprint. "E" makes the output high-impedance when disabled |
| 2026-12-23 | FPGA decoupling in 0402 | easier to rework than 0201; fits under a 0.8 mm pitch BGA to be confirmed in the trial layout |
| 2026-12-23 | FB301 sits between link R392 and +2V5 | so `+2V5` means the filtered supply at the FPGA |
| 2026-12-23 | No ESD parts on the I2S headers | board-to-board cables inside a case; add them if cables leave it |
