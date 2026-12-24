# Discrete volume control – design notes

Revision A schematic, 2026-12-24. Two differential channels. Nothing built.

Tags: **[S]** simulated, **[C]** calculated here, **[A]** assumed or from memory, check before ordering.

## 1. Decisions

| # | Decision | Reason |
|---|---|---|
| D1 | Power, interface, relays and FRAM as on the PGA4311 board | Already designed. The parts that are new are the ones to test |
| D2 | Both legs of a bit in one ADG1434 | Their switching charge cancels best [S] |
| D3 | Two 74HCT595 per channel, one for the fine and one for the coarse stage | Each stage has its own latch signal. All 6 bits of a stage change together |
| D4 | Latches run from +5VA through 10 Ω | They cannot drive the switches while +5VA is off. HCT inputs accept the STM32's 3.3 V |
| D5 | Latch signals from timer outputs: TIM1 CH1/CH4, TIM2 CH1/CH2 | The delay between the stages is set by hardware, not by code |
| D6 | Zero crossing found by the STM32's own comparators, one per channel | They compare the two buffered legs, so the common bias cancels. No extra chip |
| D7 | Mute by switching off the coarse latch outputs; 10 kΩ then pulls the switches to mute | Works without firmware, and at power-up before the latches hold valid data |
| D8 | Channels 3 and 4 open on the input header, grounded on the output header | No uncontrolled full-level signal can reach an amplifier |

## 2. Volume data

32 bits through U310, U311, U410, U411 in that order, so the last latch's data is sent first. In each latch QA to QF are bits 1 to 6 (A1–A6 fine, B1–B6 coarse), QG and QH are unused. High = resistor connected to the summing node. `gen/values.py` has the table of 121 codes. The data returns to the controller, which can compare the previous frame.

## 3. What the firmware must do

1. Shift in both channels' settings, then arm the timers. Do not shift new data until both channels have latched.
2. Latch fine first, then coarse: 0.2 µs later when turning down, 0.45 µs later when turning up [S]. Adjust both on the real board.
3. Latch at a zero crossing, or after a time limit of about 16 ms, one 0.5 dB step at a time.
4. After power-up: load the mute code and latch it, raise VOL_MUTEN, close the relays, then fade up.
5. Monitor: drive PB13 open-drain only.

The monitor and relay protection, and its limits, are the same as on the PGA4311 board (its Design-Notes, section 4).

## 4. Supplies

About 50 mA from each of +5VA and -5VA [A]: 29 mA for four OPA1612, 16 mA for two OPA1656, and a little for the signal and dividers. That is close to the PGA4311 board, so its regulators are unchanged.

The input buffer must stay below about +2.75 V, so the limit is about 1.9 Vrms per leg.

## 5. Checks

ERC 0 errors, 0 warnings. No split or merged nets. `check_design.py` traces all four legs through the exported netlist: +0.14 dB at full volume before the 100 Ω output resistor, and at most 0.10 dB error over the 120 steps with nominal parts, the same as the simulation.

## 6. Open items

1. Input protection: with the DAC on and this board off, the signal reaches the unpowered OPA1656 through the DAC's output resistance. Power both together, or add a series resistor.
2. Comparator offset, and whether COMP1/COMP2 can trigger TIM1/TIM2 directly: check in ST's data sheet and reference manual. Pin functions were checked against KiCad's symbol only.
3. 74HCT595 and op-amp figures are from memory. Check the 74HCT595's switching skew between outputs and the op-amps' supply current.
4. Price, stock and the exact part numbers of the 0.1 % resistors.
5. The simulation used 3.3 V switch drive. The board uses 5 V. Repeat it with the manufacturer's model if possible.
6. PCB: see the list in `PCB-Layout.md`.
