"""Discrete volume control floorplan. Board coordinates in mm: origin at the top-left corner, y down, seen from the top.
Each channel is one row, left to right: header, film capacitors, buffer, fine stage, coarse stage, relay, header.
The + leg is above the row's centre line and the - leg is its mirror image below. Latches sit between the rows.
Power is lower left, control lower right."""
W, H = 140.0, 100.0
ORIGIN = (50.0, 50.0)
AUDIO = 53.0                                # everything above this line is audio: +5VA inside, no +3V3
HOLES = {'H801': (3.6, 3.6), 'H802': (W - 3.6, 3.6), 'H803': (3.6, H - 3.6), 'H804': (W - 3.6, H - 3.6)}
ROW = {300: 14.0, 400: 42.0}                # centre line of each channel
XB, XF, XFA, XC, XCA = 24.6, (35.0, 46.0, 57.0), 66.4, (76.4, 87.4, 98.4), 107.8       # buffer, fine chips, fine amp, coarse chips, coarse amp
U204 = (49.0, 80.0)
FIXED = {   # ref: (x, y, rotation)
    'J501': (5.4, 28.0, 0), 'J502': (W - 5.4, 28.0, 0),
    'J201': (17.6, 93.6, 180), 'J202': (29.0, 93.6, 180),
    'C201': (11.6, 79.6, 0), 'C203': (11.6, 70.6, 0), 'C205': (22.4, 79.6, 0), 'C207': (22.4, 70.6, 0),
    'D201': (13.6, 86.2, 0), 'D202': (24.0, 86.2, 0),
    'U201': (11.4, 60.0, 0), 'U202': (22.6, 60.0, 0), 'U203': (36.0, 80.0, 0), 'U204': (*U204, 0),
    'TP201': (33.0, 62.0, 0), 'C232': (36.5, 89.6, 0),
    'U601': (95.0, 75.0, 0), 'U701': (72.0, 64.0, 180),
    'J601': (78.0, 81.0, 0), 'J701': (55.0, 66.0, 0), 'J602': (58.0, 97.4, 0),
    'J801': (86.0, 94.6, 90), 'J802': (105.0, 94.6, 90), 'J803': (W - 2.8, 70.0, 270), 'SW801': (122.0, 78.0, 0),
    **{f'D{821+i}': (W - 9.4, 57.0 + 2.4 * i, 0) for i in range(5)},
}
for n, y in ROW.items():
    k = n // 100 - 3
    for s, r, c in ((-1, 0, 0), (1, 20, 1)):                    # + leg, - leg
        up = 270 if s < 0 else 90                               # source end of the resistor away from the chip
        FIXED[f'C{n+1+c}'] = (13.4, y + s * 4.4, 0)             # film capacitors
        FIXED[f'R{n+1+r}'] = (29.4, y + s * 7.2, up)            # always connected
        for i in range(6):
            dx = -3.3 if i % 2 == 0 else 3.3
            FIXED[f'R{n+2+r+i}'] = (XF[i // 2] + dx, y + s * 7.2, up)
            FIXED[f'R{n+8+r+i}'] = (XC[i // 2] + dx, y + s * 7.2, up)
        for xa, rf, cf in ((XFA, n + 14 + r, n + 3 + 2 * c), (XCA, n + 15 + r, n + 4 + 2 * c)):       # feedback parts at the amplifier
            FIXED[f'R{rf}'] = (xa + (.8 if s < 0 else -.6), y + s * 5.4, 0); FIXED[f'C{cf}'] = (xa + (.8 if s < 0 else -.6), y + s * 7.4, 0)
    for i, x in enumerate((XB, XFA, XCA)):                      # op-amps: + leg on top, inputs left, outputs right
        FIXED[f'U{n+1+i}'] = (x, y, 270)
        FIXED[f'C{n+25+i}'] = (x - 2.5, y - 5.6, 270); FIXED[f'C{n+11+i}'] = (x + 2.7, y + 5.6, 270)
    for i, x in enumerate(XF + XC):                             # switches with a capacitor at each supply pin
        FIXED[f'U{n+4+i}'] = (x, y, 0)
        FIXED[f'C{n+14+i}'] = (x + 5.5, y - 1.7, 90); FIXED[f'C{n+28+i}'] = (x - 5.5, y + 1.7, 270)
    FIXED[f'R{631+4*k}'] = (26.2, y - 5.8, 90); FIXED[f'R{633+4*k}'] = (24.2, y + 5.8, 270)       # zero-crossing taps, right at the buffer
    FIXED[f'K{501+k}'] = (120.0, y, 90)
    for j, x in ((10, XF[1]), (11, XC[1])):                     # latches, outputs towards their own row
        FIXED[f'U{n+j}'] = (x - 5 + 10 * k, 28.0, 270 if k == 0 else 90)
KEEPOUT = [(28.0, y - 9.0, 112.6, y + 9.0, 'F') for y in ROW.values()]        # the resistor and switch rows: only the parts placed above
LABELS = [('J501  FROM DAC', 11.0, 28.0, 90, 1), ('J502  TO BUF / AMP', W - 11.6, 28.0, 90, 1),
          ('+9V', 17.6, 88.2, 0, .9), ('GND', 12.6, 88.2, 0, .9), ('GND', 28.6, 88.2, 0, .9), ('-9V', 24.0, 88.2, 0, .9),
          ('J801  I2C HOST', 86.0, 89.0, 0, .9), ('J802  I2C LINK', 105.0, 89.0, 0, .9), ('KNOB', W - 5.4, 75.0, 90, .9),
          ('CONFIG', 122.0, 69.8, 0, .9), ('U601 SWD', 78.0, 76.4, 0, .8), ('U701 SWD', 55.0, 61.4, 0, .8), ('UART', 60.5, 94.8, 0, .8),
          ('OHDSP VOL-DISCRETE  rev A', 70.0, 2.2, 0, 1.3), ('CH 1', 24.6, 22.4, 0, 1), ('CH 2', 24.6, 33.6, 0, 1)] + \
         [(t, W - 4.4, 57.0 + 2.4 * i, 0, .8) for i, t in enumerate(('PWR', 'STAT', 'MUTE', 'MON', 'FAULT'))]
