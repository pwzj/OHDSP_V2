"""Parts shared by this board's sheet scripts: resistors, capacitors, beads, LEDs, test points, the buck and the FPGA.

Every sheet script starts with
    from parts import *
"""
import csv, os
from common import new_sheet, finish, lib, BOARD_DIR   # noqa: F401  (re-exported to the sheet scripts)
from sx import kid, kids

V1, PFP, VFP, ICF = 'OHDSP_V1_Symbols:', 'OHDSP-Passives:', 'OHDSP-V1-Footprints:', 'OHDSP-ICs-Semis:'
RAILS = {'GND', 'VIN_DC', '+5V', '+3V3', '+1V1', '+2V5', '+3.3VA'}
FPGA = 'OHDSP_IC_FPGA:LFE5U-85F-6BG381x'

# value -> (printed value, package, MPN)
CAPS = {
    '100n':     ('100nF/16V X7R', '0402', 'CC0402KRX7R7BB104'),
    '100n50':   ('100nF/50V X7R', '0402', 'CC0402KRX7R9BB104'),
    '33n':      ('33nF/16V X7R', '0402', 'CC0402KRX7R7BB333'),
    '10p':      ('10pF/50V C0G', '0402', 'CC0402JRNPO9BN100'),
    '1u':       ('1uF/10V X5R', '0402', 'GRM155R61A105KE15'),
    '4u7':      ('4.7uF/16V X5R', '0603', 'CL10A475KO8NNNC'),
    '10u':      ('10uF/10V X5R', '0603', 'GRM188R61A106KE69'),
    '10u25':    ('10uF/25V X5R', '0805', 'CC0805KRX5R8BB106'),
    '22u6':     ('22uF/6.3V X5R', '0603', 'GRM188R60J226MEA0'),
    '22u10':    ('22uF/10V X5R', '0805', 'GRM21BR61A226ME44'),
    '22u16':    ('22uF/16V X5R', '0805', 'GRM21BR61C226ME44'),
    '47u':      ('47uF/10V X5R', '0805', 'GRM21BR61A476ME15'),
}
CFP = {'0402': 'C_0402_1005Metric', '0603': 'C_0603_1608Metric', '0805': 'C_0805_2012Metric'}
RMPN = {'0R': 'RC0402JR-070RL', '33R': 'RC0402FR-0733RL', '330R': 'RC0402FR-07330RL', '1K': 'RC0402FR-071KL',
        '2K2': 'RC0402FR-072K2L', '4K7': 'RC0402FR-074K7L', '5K1': 'RC0402FR-075K1L', '10K': 'RC0402FR-0710KL',
        '11K5': 'RC0402FR-0711K5L', '20K': 'RC0402FR-0720KL', '36K': 'RC0402FR-0736KL', '56K': 'RC0402FR-0756KL',
        '82K': 'RC0402FR-0782KL', '91K': 'RC0402FR-0791KL', '100K': 'RC0402FR-07100KL', '110K': 'RC0402FR-07110KL',
        '240K': 'RC0402FR-07240KL', '300K': 'RC0402FR-07300KL',
        '7K5 0.1%': 'RT0402BRD077K5L', '20K 0.1%': 'RT0402BRD0720KL'}


class Kit:
    """Short names for placing the usual small parts on one sheet."""

    def __init__(self, sh):
        self.sh = sh

    def res(self, ref, a, b, val, x=0, y=0, dnp=False):
        self.sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp,
                     fields={'Footprint': PFP + 'R_0402_1005Metric', 'MPN': RMPN[val]})

    def link(self, ref, a, b, val, size, mpn, x=0, y=0, dnp=True):
        fp = {'0805': 'R_0805_2012Metric', '1206': 'R_1206_3216Metric'}[size]
        self.sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': PFP + fp, 'MPN': mpn})

    def cap(self, ref, a, val, x=0, y=0, b='GND', dnp=False, near=None):
        text, size, mpn = CAPS[val]
        self.sh.part(V1 + 'C', ref, x, y, {1: a, 2: b}, value=text, dnp=dnp, near=near,
                     fields={'Footprint': PFP + CFP[size], 'MPN': mpn})

    def bead(self, ref, a, b, ohms, x=0, y=0):
        val, mpn = {120: ('120R@100MHz', 'BLM18PG121SN1D (Murata)'), 600: ('600R@100MHz', 'BLM18AG601SN1D (Murata)')}[ohms]
        self.sh.part('OHDSP_Discretes:FerriteBead', ref, x, y, {1: a, 2: b}, value=val, fields={'MPN': mpn})

    def tp(self, ref, net, x=0, y=0):
        self.sh.part(V1 + 'CONN_1', ref, x, y, {1: net}, value='TP ' + net, fields={'Footprint': VFP + 'TP-1mm'})

    def led(self, n, drive, colour, x=0, y=0, gnd='GND'):
        """LED Dn with its 1K resistor Rn, lit when `drive` is high"""
        mpn = {'Green': '19-217/G7C-AN1P2/6T (Everlight)', 'Blue': '19-217/BHC-ZL1M2RY/6T (Everlight)'}[colour]
        self.res(f'R{n}', drive, f'D{n}_A', '1K', x, y)
        self.sh.part(V1 + 'LED', f'D{n}', x, y, {1: f'D{n}_A', 2: gnd}, value=colour,
                     fields={'Footprint': VFP + 'SMD-0603-LED', 'MPN': mpn})

    def tps62933(self, u, x, y, name, vin, en, rt, ind, top, bot, out, vin_caps):
        """TPS62933 buck. `name`_REG is the regulator side of the output: the feedback and the output capacitors stay
        there, so an open supply link can never open the feedback loop. n is the first of ten C/R numbers."""
        n = int(u[1:]) % 100 * 10 + int(u[1]) * 100 - 10 + 1          # U201 -> 201, U302 -> 311
        sw, fb, reg = f'{name}_SW', f'{name}_FB', f'{name}_REG'
        self.sh.part('OHDSP_IC_Power:TPS62933', u, x, y,
                     {1: rt, 2: en, 3: vin, 4: 'GND', 5: sw, 6: f'{name}_BST', 7: f'{name}_SS', 8: fb}, value='TPS62933DRLR')
        lval, lmpn, lfp = ind
        self.sh.part(V1 + 'INDUCTOR', f'L{u[1:]}', x, y, {1: sw, 2: reg}, value=lval, fields={'Footprint': PFP + lfp, 'MPN': lmpn})
        self.cap(f'C{n}', vin, vin_caps[0], x, y, near=u)
        self.cap(f'C{n+1}', vin, vin_caps[0], x, y, near=u)
        self.cap(f'C{n+2}', vin, vin_caps[1], x, y, near=u)
        self.cap(f'C{n+3}', f'{name}_BST', '100n', x, y, b=sw)
        self.cap(f'C{n+4}', f'{name}_SS', '33n', x, y)
        self.res(f'R{n}', reg, fb, top, x, y)
        self.res(f'R{n+1}', fb, 'GND', bot, x, y)
        self.cap(f'C{n+5}', reg, '10p', x, y, b=fb, dnp=True)
        for i, c in enumerate(out):
            self.cap(f'C{n+6+i}', reg, c, x, y)


def fpga_unit(sh, unit, nets, x, y):
    """One unit of the FPGA. Balls missing from `nets` get a no-connect flag. The symbol stacks its supply balls on one
    drawn pin; the hidden ones are added to the expected list so that verify.py checks every ball."""
    rails = {'VCC': '+1V1', 'VCCAUX': '+2V5', 'GND': 'GND'}
    conns, seen, stacked = {}, {}, []
    pins = lib().pins(FPGA, unit)
    hidden = {kid(p, 'number')[1] for s in kids(lib().get(FPGA), 'symbol') for p in kids(s, 'pin') if kid(p, 'hide')}
    for ball, (px, py, _, name, ptype) in sorted(pins.items(), key=lambda t: t[0] in hidden):
        if name == 'RESERVED':
            continue                                   # Lattice: leave open. The pin type is already "no connect"
        net = rails.get(name) or ('+3V3' if name.startswith('VCCIO') else nets.get(ball, 'NC'))
        if (px, py) in seen:
            assert seen[px, py] == net
            stacked.append((ball, net))
        else:
            assert ball not in hidden, ball
            seen[px, py] = conns[ball] = net
    missing = set(nets) - set(conns)
    sh.part(FPGA, 'U401', x, y, conns, value='LFE5U-85F-6BG381C', unit=unit)
    for ball, net in stacked:
        sh.expected['U401', ball] = net
    return missing


def fpga_pins():
    """[(ball, net)] from the design's pin list. FPGA mcu_rx/mcu_tx become FPGA_RX/FPGA_TX, because the STM32's own
    MCU_TX and MCU_RX are the opposite ends of the same two wires."""
    path = os.path.join(BOARD_DIR, '..', 'DEV-DSP-ECP5', 'FPGA-Pins-RevA.csv')
    rename = {'mcu_rx': 'FPGA_RX', 'mcu_tx': 'FPGA_TX'}
    return [(r['Ball'], rename.get(r['Signal']) or r['Signal'].upper().replace('[', '').replace(']', ''), r)
            for r in csv.DictReader(open(path, encoding='utf8'))]
