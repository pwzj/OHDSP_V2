# VOL-DISCRETE – resistor and switch volume control

Two-channel differential volume control made of 0.1 % resistors, ADG1434 switches and op-amps, to compare with the PGA4311 board.

**Status: revision A schematic for two differential channels. One leg and a differential pair simulated. First layout made, not ready to order. No firmware, nothing built.**

![Top](PCB-Top.png)

## Circuit

DAC → 4.7 µF → OPA1656 buffer → fine stage → coarse stage → 100 Ω → output

- Fine stage: 0 to -9.5 dB in 0.5 dB steps, six switches. Coarse stage: 0 to -50 dB in 10 dB steps, six switches. All coarse switches off is mute.
- Each switch joins its resistor to an op-amp's virtual ground or to GND, so there are only millivolts of signal across it.
- Both stages invert, so the output has the same polarity as the input.
- Supplies ±5 V. The switch inputs accept 3.3 V logic.
- A differential channel needs two legs: 6 × ADG1434, 1 × OPA1656 and 2 × OPA1612.

## Board schematic

`KiCad-Project/VOL-DISCRETE.kicad_pro`, also as [Schematic.pdf](Schematic.pdf). The first board layout, 140 × 100 mm, is described in [PCB-Layout.md](PCB-Layout.md). Decisions and open items are in [Design-Notes.md](Design-Notes.md), connectors in [CONNECTORS.md](CONNECTORS.md).

| Sheet | Refs | Content |
|---|---|---|
| Power | 2xx | same as the PGA4311 board |
| Channel_1, Channel_2 | 3xx, 4xx | both legs of a channel, its volume latches and mute |
| Audio_IO | 5xx | headers and mute relays |
| Controller | 6xx | STM32, latch timing, zero-crossing detection, FRAM |
| Monitor | 7xx | second STM32, checks both legs of each input and output |
| Interface | 8xx | same as the PGA4311 board |

## Simulated results, one leg

| Item | Result | PGA4311 data sheet |
|---|---|---|
| Range | 0 to -59.5 dB, and mute | +31.5 to -95.5 dB |
| Step size | 0.41 to 0.59 dB | 0.5 dB |
| Level error, nominal parts | -0.03 to +0.10 dB from the 0 dB setting | ±0.05 dB typical |
| Level error, 400 random legs | 0.12 dB worst | – |
| Mismatch between two legs | 0.02 dB typical, 0.04 dB worst | – |
| Noise, 20 Hz to 20 kHz | 1.70 µV at 0 dB, 1.00 µV at -10 dB, 0.82 µV at -40 dB | 2.5 µV typical, 4 µV maximum, at 0 dB |
| Distortion from the switches only, 1 kHz | 0.00003 % at 1 Vrms, 0.00005 % at 1.5 Vrms | 0.0002 % THD+N (A grade), whole chip |
| 20 kHz response | -0.015 dB, no peaking | – |
| Time to settle after a step | under 5 µs | – |

## Simulated results, differential pair

Both legs together, with assumed part mismatch: ±10 % switch charge, ±3 % delay within a chip and ±15 % between chips.

| Item | Result |
|---|---|
| Noise, 20 Hz to 20 kHz | 2.40 µV at 0 dB, 1.42 µV at -10 dB, 1.22 µV at -20 dB |
| Click with no signal | 37 µV typical, 179 µV worst (8 sets of parts) |
| The same with each leg in its own chips | 109 µV typical, 739 µV worst |
| Click at a 10 dB range change, signal at its peak | 0.7 mV worst, on a level change of 49 mV |
| Click at a 10 dB range change, within 50 mV of a zero crossing | 0.1 mV worst |

Clicks are peak values in the audio band. For one leg with both stages switched together they were 2.9 mV with no signal and 8.9 mV at a signal peak.

**Rules for the board and firmware**

1. Put the same bit of both legs in the same ADG1434. Their charge then cancels best. Still six chips per differential channel.
2. Give the fine and coarse stages separate latch signals, timed by the STM32. Switch the coarse stage 0.2 µs after the fine stage when turning down, and 0.45 µs after it when turning up. Longer waits are worse: 2 µs gives up to 129 mV.
3. Change at a zero crossing, with a time limit for silence. This also removes the click that any 0.5 dB step makes by itself.

## What the simulation does not show

- The models in `volume_models.lib` are ours, built from data sheet figures. Analog Devices offers an LTspice model of the ADG1434. It was not used.
- The op-amp models have no distortion, clipping or slewing. The op-amps will probably set the real distortion.
- The shape of the on-resistance change near 0 V is assumed, and steeper than the data sheet's flatness figure.
- OPA1612 current noise (1.7 pA/√Hz) is from memory. Low-frequency noise is not modelled in the OPA1612.
- No data sheet figure for charge and delay mismatch was found, so the values used for the pair are assumed. The switching delays need adjusting on a real board.
- Board leakage, crosstalk, supply noise and temperature are not included. The mute figure of -157 dB is therefore not realistic.
- The OPA1656 input must stay below +2.75 V on ±5 V supplies, so the limit is about 1.9 Vrms per leg.

## Files

| File | What |
|---|---|
| `Simulation/VOL-DISCRETE-Leg.kicad_pro` | KiCad 10 project. Open the schematic, then Inspect > Simulator, and run. `N0` sets the volume |
| `Simulation/volume_models.lib` | SPICE models |
| `gen/generate.py` | writes the board schematic from `gen/parts.py` and `gen/sheets/`. Refuses to overwrite sheets edited in KiCad |
| `gen/check.sh`, `gen/check_design.py`, `gen/lint.py` | ERC and nets; pins, audio path and the gain of every volume code; overlapping text |
| `pcb/` | scripts that placed, routed and checked the board |
| `gen/values.py` | resistor values and the table of switch settings for each volume |
| `gen/make_sim.py` | writes the schematic, symbols and models. Overwrites hand edits |
| `gen/run_sim.py` | simulates one leg with KiCad's ngspice, about 30 seconds |
| `gen/run_pair.py` | simulates the pair, about 50 seconds. `sweep` tries different coarse stage delays |
| `Simulation/results*.txt` | output of these scripts |
