# VOL-PGA4311 – differential volume control

Four-channel volume control for the DAC-AK4458 and DAC-ADAU1966. The signal stays differential from input to output. Use two boards for the AK4458 and four for the ADAU1966.

**Status: revision A schematic and first layout. Not built, not ready to order, and no firmware yet.**

- Two PGA4311 volume chips, 0.5 dB steps, ±0.05 dB typical matching
- One STM32 ramps the volume, and a second one checks it and can only mute
- Relays ground every output without power, during reset or after a fault
- Volume stored in FRAM, with no battery
- Knob or I2C control; ±9 V supply; 100 × 100 mm

![Top](PCB-Top.png)

| File | What |
|---|---|
| [Design-Notes.md](Design-Notes.md) | decisions, calculations, fault handling, open items |
| [PCB-Layout.md](PCB-Layout.md) | layout result and what to fix before ordering |
| [CONNECTORS.md](CONNECTORS.md) | connectors, switches, LEDs |
| [HANDOFF.md](HANDOFF.md) | how to continue the work |
| `KiCad-Project/` | KiCad 10 project |
| `gen/`, `pcb/` | scripts that made the schematic and the board |
