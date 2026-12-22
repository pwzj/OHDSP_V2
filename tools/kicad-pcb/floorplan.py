"""Streamer floorplan: board coordinates in mm, origin = top-left corner, y down, viewed from the top."""
W, H = 150.0, 100.0
ORIGIN = (70.0, 50.0)                       # board corner on the A4 sheet
HOLES = [(5, 5), (145, 5), (5, 95), (145, 95)]

# ref: (x, y, rotation) - position of the footprint origin
FIXED = {
    # MPU + DDR4: same relative position as ST EV1 (U27/U29), turned 90 deg, so ST's routing pattern can be reused
    'U1': (72.0, 53.0, 90), 'U201': (79.58, 30.3, 0),
    # right edge: external connectors
    'J1001': (138.6, 15.4, 180), 'J1002': (146.9, 27.4, 90), 'J801': (150.0, 51.0, 90), 'U903': (141.9, 68.5, 0),
    # top edge: power in, microSD, SPI
    'J101': (11.8, 5.6, 0), 'J102': (22.2, 5.6, 0), 'J601': (39.2, 9.0, 180),
    'J301': (58.8, 5.6, -90), 'J302': (81.95, 5.6, -90), 'J303': (105.1, 5.6, -90), 'J304': (128.25, 5.6, -90),
    # left edge: I2C
    'J305': (5.6, 20.0, 0), 'J306': (5.6, 38.2, 0), 'J307': (5.6, 56.4, 0), 'J308': (5.6, 74.6, 0),
    # bottom edge: I2S (28.2 mm pitch leaves room for the boxed 2x8), then debug and controls
    'J901': (23.4, 94.4, 90), 'J902': (51.6, 94.4, 90), 'J903': (79.8, 94.4, 90),
    'J501': (100.2, 95.0, 90), 'J502': (97.7, 87.4, 0), 'SW501': (108.0, 88.6, 0),
    'SW101': (122.4, 93.6, 0), 'SW502': (129.4, 93.6, 0), 'SW1001': (136.4, 93.6, 0), 'J401': (110.0, 84.0, 0),
    # Pi header: inner row, HAT extends towards the top of the board
    'J1101': (92.5, 79.0, -90),
    # M.2 socket next to the MPU PCIe balls, card points at the connector edge
    'J701': (99.4, 32.0, 90),
    'U702': (89.0, 47.5, 90),
    # input and bucks, top left
    'JP101': (21.5, 13.0, 0), 'F101': (14.6, 14.0, 0), 'D101': (14.6, 19.0, 0), 'C101': (17.4, 26.0, 0),
    'U102': (36.5, 24.0, 0), 'L101': (29.8, 24.0, 0),
    'U1302': (24.5, 38.5, 0), 'L1302': (17.8, 38.5, 0),
    'U1301': (24.5, 53.0, 0), 'L1301': (17.8, 53.0, 0),
    # PMIC beside the MPU, EV1 orientation
    'U101': (46.0, 57.0, 90),
    'U603': (52.0, 32.5, 0),
    # USB-A: ESD, power switch and bulk cap at the connector
    'U1002': (128.0, 15.4, 0), 'U1001': (122.0, 13.6, 0), 'C1002': (122.0, 17.6, 0),
    # LEDs above the buttons
    'D102': (122.4, 86.0, 0), 'D1001': (129.4, 86.0, 0), 'D1002': (136.4, 86.0, 0),
    # Ethernet PHY
    'U801': (110.0, 53.0, 180),
    # audio clocks
    'X901': (16.0, 80.5, 0), 'X902': (22.0, 80.5, 0), 'U901': (28.5, 80.5, 0), 'U902': (37.0, 80.5, 0),
}
# keep free of parts: (x0, y0, x1, y1, sides)
KEEPOUT = [
    (60.6, 41.6, 83.4, 64.4, 'F'),          # BGA escape ring
    (68.0, 37.6, 85.2, 43.6, 'FB'),         # DDR bus channel MPU <-> DDR4
    (102.0, 20.4, 131.2, 43.6, 'F'),         # M.2 card
    (0, 0, 9.4, 9.4, 'FB'), (140.6, 0, 150, 9.4, 'FB'), (0, 90.6, 9.4, 100, 'FB'), (140.6, 90.6, 150, 100, 'FB'),
    (9.4, 89.6, 93.95, 100, 'F'),           # boxed 2x8 I2S headers
]
