"""Resistor values and volume code table for one leg of the discrete volume control. Used by make_sim.py and run_sim.py."""
import math
RF = 1500.0
RON = 7.0                                                   # ADG1434 typical at +/-5 V
FINE0 = 4640.0                                              # always connected
FINE = [4640.0, 7500.0, 15000.0, 35700.0, 64900.0, 147000.0]     # A1..A6, 0 to -9.5 dB
COARSE = [2150.0, 6800.0, 21500.0, 68000.0, 215000.0, 464000.0]   # B1..B6, 0 to -50 dB
STEPS = 120                                                 # 0 to -59.5 dB; code 120 is mute


def fine_gain(m, r0=FINE0, r=FINE, ron=RON, rf=RF):
    return rf / r0 + sum(rf / (x + ron) for k, x in enumerate(r) if m >> k & 1)


def coarse_gain(m, r=COARSE, ron=RON, rf=RF):
    return sum(rf / (x + ron) for k, x in enumerate(r) if m >> k & 1)


def table():
    """[(fine mask, coarse mask)] for 0, -0.5 ... -59.5 dB, then mute. Coarse level k switches off B1..Bk."""
    fine = []
    for n in range(20):
        fine.append(min(range(64), key=lambda m: abs(20 * math.log10(fine_gain(m)) + n / 2)))
    return [(fine[n % 20], 63 & ~((1 << n // 20) - 1)) for n in range(STEPS)] + [(fine[19], 0)]
