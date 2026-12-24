# Differential volume control – design notes

Started 2026-12-24. Revision A: first schematic and layout. Nothing has been built, and the firmware is not written.

Tags: **[D]** read in a data sheet, **[C]** calculated here, **[A]** assumed, check before ordering.

## 1. What it does

- Four differential channels in, four out. One board per 2×10 output header: two for a DAC-AK4458, four for a DAC-ADAU1966.
- Input and output headers have the same pinout, so it fits between a V1 DAC board and the BUF-DiffToSE-ADAU1966.
- The signal stays differential all the way through.
- First priority: the volume never changes suddenly, and any fault ends in mute.

## 2. Decisions

| # | Decision | Reason |
|---|---|---|
| D1 | PGA4311 volume chips, not motorised pots | ±0.05 dB typical matching [D]. An ALPS RK27 pot is within 3 dB to -60 dB and lasts 15,000 cycles [D] |
| D2 | One chip channel per leg, two chips per board | No op-amps in the signal path. About 3 dB better chip noise than converting to single-ended [C] |
| D3 | Both legs of a channel in the same chip | Best matching, and both get a new setting from the same transfer |
| D4 | 4.7 µF film input capacitors | Both DAC boards have DC on their outputs, which would click at each step. Film does not dry out |
| D5 | Two separate STM32s | The controller sets the volume. The monitor only measures and mutes |
| D6 | Relays that ground the outputs when released | No power, a reset or a fault all mean mute |
| D7 | Linear regulators only | Low noise. +5 V analogue is the V1 DAC board circuit, and the inputs are the V1 BUF board's |
| D8 | FRAM for the stored volume | No battery and no practical write limit |

## 3. Signal path (each leg)

Header → 4.7 µF film → PGA4311 → 100 Ω 0.1 % → relay → header

| Item | Value |
|---|---|
| Maximum per leg | 7.5 Vpp [D]. AK4458 gives 2.8 Vpp [D], ADAU1966 about 4.2 Vpp [A] |
| Low-frequency corner | 3.4 Hz, -0.12 dB at 20 Hz [C] |
| Source seen by the chip | 340 Ω from the DAC board. TI recommends 600 Ω or less [D] |
| Output resistance | 100 Ω, against 340 Ω direct from the DAC |

With the BUF board, the lower output resistance raises the level by about 1.4 dB [C]. Fit 340 Ω for R501–R508 to keep the V1 level.

## 4. How sudden changes are prevented

| Layer | Hardware | Firmware must |
|---|---|---|
| Ramp | ZCEN tied high: the chip changes at a zero crossing, or after 16 ms [D] | move 0.5 dB at a time, 20 ms apart, and refuse gain above 0 dB |
| Only one writer | Only U601 is wired to the volume chips. Host RST and MUTE are inputs to it, not a reset | treat host levels as requests and ramp to them |
| Verify | Chip data out returns to U601 | compare the previous frame that is shifted back, and mute if it differs |
| Memory | FRAM on its own bus | keep two copies with checksums. Stay muted if both are bad |
| Power-up | Chips start muted for about 100 ms, then at code 0 [D]. Relays start released | set the level and unmute the chips first, close the relays, then fade up |
| Supply failure | Chips mute below about ±3.2 V [D]. U601 senses +9 V | mute as soon as +9 V falls |
| Monitor | U701 reads 4 inputs, 8 outputs and both 5 V supplies. It can pull the chips' mute low and release the relays | trip if a leg is too loud, or if gain rises faster than the ramp allows, whatever U601 says |
| Crash | Relays need both Q501 (U601) and Q502 (U701) | use the hardware watchdog in both STM32s |

**Limits of this protection**
- A fault is stopped after it starts. The relay takes up to 3 ms [D], plus the monitor's detection time, so a few milliseconds can get through [A].
- The monitor needs signal to measure gain. In silence it can only check the settings it is told.
- It measures before the relays, so it cannot see a relay contact that has welded.
- After the serial data comes back correct, a chip could still apply a wrong gain. The monitor is what covers this.

**DC while muted:** the sense network puts about 0.3 V on a muted chip output [C]. That is why the relays must close only after the chips are unmuted.

## 5. Power

Input ±8 to ±12 V on two screw terminals, normally the ±9 V of PSU-5V-6V-Dual9V.

| Rail | Regulator | Load | Loss at ±9 V [C] |
|---|---|---|---|
| +5VA, 4.97 V | TPS7A4501, V1 circuit | about 46 mA (22 mA max per chip [D]) | 0.17 W |
| -5VA, 5.02 V | LM337, SOT-223 | about 58 mA (24 mA max per chip [D], plus divider) | 0.21 W |
| +5VD, 5.02 V | LM317M | about 130 mA with relays on [A] | 0.47 W |
| +3V3 | TLV1117LV33 from +5VD | about 35 mA [A] | 0.06 W |

- Total from the supply: about 180 mA at +9 V and 60 mA at -9 V. At ±12 V, U203 loses about 0.9 W, so check its temperature.
- The chips' digital supply must stay within 0.3 V of their analogue supply [D]. It comes from +5VA through 10 Ω.
- **Power this board and the DAC together.** With the DAC on and this board off, the signal feeds the unpowered chips through 340 Ω, up to about 6 mA [C].

## 6. Monitor inputs

47 kΩ and 22 kΩ to a 2.41 V bias: 0 V reads 1.64 V, and ±5 V fits the 0–3.3 V converter. `gen/check_design.py` checks this. The inputs are sensed on the DAC side of the capacitors, so the DAC's DC offset also shows whether a DAC is connected.

## 7. Control

- **I2C, 2×4, V2 pinout.** Two in parallel, so boards can be chained. The host has the pull-ups. This board is a slave with its address on SW801.
- **Knob:** encoder with push switch on J803.
- **Several boards together:** the host sends every board the same level. How boards follow one knob without a host is still open: one board would have to become the I2C master.

## 8. Libraries

`tools/kicad-gen/addstock_volume.py` added PGA4311, LM337_SOT223, FM24CL16B, Omron_G6K-2 and their footprints, copied from KiCad 10.

## 9. Open items

1. ADAU1966 full-scale level: from memory, its data sheet could not be read. Measure or check it.
2. Check stock, price and status of PGA4311UA, FM24CL16B-G, LM337IMP and the film capacitors, and the capacitors' real size against the footprint.
3. LM337 output capacitor: 47 µF electrolytic with 100 nF. Check against its data sheet.
4. STM32G0B1 pin functions were checked against KiCad's symbol, not ST's data sheet.
5. Write and test the firmware for both STM32s. Test the monitor by forcing wrong gains into a dummy load.
