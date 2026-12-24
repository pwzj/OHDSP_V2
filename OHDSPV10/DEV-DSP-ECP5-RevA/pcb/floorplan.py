"""Tile DSP revision A floorplan. Board coordinates in mm: origin at the top-left corner, y down, seen from the top."""
W, H = 100.0, 100.0
ORIGIN = (50.0, 50.0)                       # board corner on the drawing sheet
HOLES = {'H1001': (3.6, 3.6), 'H1002': (96.4, 3.6), 'H1003': (3.6, 96.4), 'H1004': (96.4, 96.4)}
FPGA = (46.5, 42.0)

def buck(u, l, c_in, c_hf, c_bst, c_out, x, y, turn, lx=5.3, out=9.4, pitch=2.5):
    """TPS62933 with its power parts. Drawn with the input on the left and the output on the right; turn=180 swaps them"""
    o = {u: (0, 0, 0), l: (lx, 1.6, 0), c_hf: (-2.0, .5, 270), c_bst: (2.2, .1, 270)}
    for i, c in enumerate(c_in): o[c] = (-3.9 - 2.4 * i, 1.0, 270)
    for i, c in enumerate(c_out): o[c] = (out + pitch * i, 1.6, 270)
    s = -1 if turn == 180 else 1
    return {r: (round(x + s * a, 3), round(y + s * b, 3), (q + turn) % 360) for r, (a, b, q) in o.items()}

# ref: (x, y, rotation[, side]) - position of the footprint origin
FIXED = {
    'U401': (*FPGA, 0), 'U601': (71.0, 42.6, 180),
    # top edge: I2S 1-3
    'J901': (21.4, 5.2, -90), 'J902': (50.0, 5.2, -90), 'J903': (78.6, 5.2, -90),
    # right edge: I2S 4, 7, 8
    'J904': (94.8, 24.0, 180), 'J907': (94.8, 48.8, 180), 'J908': (94.8, 69.7, 180),
    # left edge: I2S 5, 6, SPI host, USB-C
    'J905': (5.2, 20.2, 0), 'J906': (5.2, 41.1, 0), 'J1001': (5.2, 63.2, 0), 'J701': (3.7, 82.2, 270),
    # bottom edge: serial headers, I2C, JTAG, expansion, power in
    'J703': (10.4, 98.0, 0), 'J704': (18.9, 98.0, 0), 'J1002': (35.6, 94.8, 90),
    'J1003': (84.2, 28.6, 0), 'J401': (38.0, 88.4, 0),
    'J202': (78.6, 93.6, 180), 'J201': (89.2, 93.6, 180),
    # controller, flash, buttons
    'U701': (21.0, 60.0, 0), 'U702': (12.4, 82.2, 90), 'J702': (18.0, 75.4, 0), 'SW701': (18.0, 88.4, 90), 'SW702': (30.0, 86.0, 90),
    'U402': (33.0, 56.5, 90),
    # clocks
    'X801': (13.6, 26.2, 0), 'X802': (13.6, 32.2, 0), 'U801': (13.6, 20.8, 0),
    'U802': (20.0, 22.0, 0), 'U803': (20.0, 29.2, 0), 'U804': (20.0, 36.4, 0),
    'U901': (74.0, 17.5, 90),
    'C210': (79.8, 73.6, 180), 'F201': (95.4, 90.0, 90), 'D201': (94.4, 84.0, 180),
    # supply links, next to their regulators
    'R391': (42.6, 63.1, 180), 'R390': (40.2, 75.5, 180),
    # LEDs
    **{f'D{1021 + i}': (31.0, 32.4 + 2.2 * i, 0) for i in range(6)}, 'JP201': (63.2, 97.6, 0), 'TP202': (72.6, 87.2, 0), 'TP309': (36.0, 70.0, 0),
}
FIXED.update(buck('U201', 'L201', ['C201', 'C202'], 'C203', 'C204', ['C207', 'C208', 'C209'], 81.0, 83.6, 180, 6.4, 11.4, 2.4))
FIXED.update(buck('U302', 'L302', ['C311', 'C312'], 'C313', 'C314', ['C317', 'C318'], 58.0, 63.6, 180))
FIXED.update(buck('U301', 'L301', ['C301', 'C302'], 'C303', 'C304', ['C307', 'C308', 'C309'], 58.0, 76.0, 180))

x, y = FPGA
# vias under the FPGA core that no capacitor may cover: supply on the ring of +1V1 balls, ground in the middle
CORE_VIAS = [('+1V1', x + a, y + c) for a, c in ((-1.6, -1.6), (1.6, -1.6), (-1.6, 1.6), (1.6, 1.6), (-1.6, 0), (1.6, 0), (0, -1.6), (0, 1.6), (-1.6, .8), (1.6, .8), (-.8, 1.6), (.8, 1.6))] + \
            [('GND', x + a, y + c) for a, c in ((0, 0), (-.8, 0), (.8, 0), (0, -.8), (0, .8))]
# keep free of parts: (x0, y0, x1, y1, sides)
KEEPOUT = [
    (60.8, 64.6, 65.4, 66.1, 'F'), (60.8, 77.0, 65.4, 78.5, 'F'),   # +5 V copper and vias at the buck inputs
    (x - 10.2, y - 14.5, x + 14.0, y + 10.0, 'F'),       # room to fan out round the FPGA
    (x + 8, y - 9.5, 78.6, y + 11, 'F'),                  # SDRAM tracks
    (x - 10.2, y - 16.0, x + 18.0, y - 3.8, 'B'),            # audio signals change layer here
    (x + 3.8, y - 8.6, 64.0, y + 5.5, 'B'),               # SDRAM signals change layer here
    (x - 8.6, y - 8.6, x - 3.8, y + 8.6, 'B'),            # controller, flash and JTAG signals
]

# silkscreen labels: text, x, y, angle, height
LABELS = [('J901  I2S 1', 21.4, 10.7, 0, 1), ('J902  I2S 2', 50.0, 10.7, 0, 1), ('J903  I2S 3', 78.6, 10.7, 0, 1),
          ('J904  I2S 4', 89.3, 24.0, 90, 1), ('J907  I2S 7', 89.3, 48.8, 90, 1), ('J908  I2S 8', 89.3, 69.7, 90, 1),
          ('J905  I2S 5', 10.7, 20.2, 90, 1), ('J906  I2S 6', 10.7, 41.1, 90, 1), ('J1001  SPI HOST', 10.7, 63.2, 90, 1),
          ('J703  MCU UART', 13.0, 95.6, 0, .8), ('J704  FPGA UART', 20.2, 94.2, 0, .8), ('J1002  I2C', 35.6, 90.1, 0, .8), ('J401  FPGA JTAG', 44.3, 86.6, 0, .8),
          ('J1003  EXP', 84.2, 20.2, 0, .8), ('J702  STM32 SWD', 18.0, 70.8, 0, .8), ('5V SEL  EXT - BUCK', 65.8, 95.6, 0, .8),
          ('J202  5V  +', 77.2, 87.8, 0, .8), ('J201  7-18V  +', 86.2, 87.8, 0, .8), ('RESET', 18.0, 84.5, 0, .8), ('BOOT', 30.0, 82.1, 0, .8),
          ('OHDSP Tile DSP  rev A', 72.0, 58.2, 0, 1.4)] + \
         [(t, 27.9, 32.4 + 2.2 * i, 0, .8) for i, t in enumerate(('LED0', 'LED1', 'LED2', 'LED3', 'STAT', 'USER'))]
