"""Parts shared by this board's sheet scripts. Every sheet script starts with: from parts import *"""
from common import new_sheet, new_drawing, finish, lib   # noqa: F401  (re-exported)

V1, PFP, VFP, ICF = 'OHDSP_V1_Symbols:', 'OHDSP-Passives:', 'OHDSP-V1-Footprints:', 'OHDSP-ICs-Semis:'
RAILS = {'GND', '+9VA', '-9VA', '+5VA', '-5VA', '+5VD', '+3V3'}
CAPS = {   # value -> (printed value, package, MPN)
    '470p': ('470pF/50V C0G', '0603', 'CC0603JRNPO9BN471'),
    '10n':  ('10nF/50V X7R', '0603', 'CC0603KRX7R9BB103'),
    '100n': ('100nF/50V X7R', '0603', 'CC0603KRX7R9BB104'),
    '1u':   ('1uF/16V X7R', '0603', 'CL10B105KO8NNNC'),
    '10u':  ('10uF/16V X5R', '0805', 'CL21A106KOQNNNE'),
    '10u25': ('10uF/25V X5R', '0805', 'CC0805KRX5R8BB106'),
}
CFP = {'0603': 'C_0603_1608Metric', '0805': 'C_0805_2012Metric'}
RVAL = {'10R': '10R', '47R': '47R', '120R': '120R', '330R': '330R', '360R': '360R', '1K': '1K', '2K2': '2K2', '2K7': '2K7', '4K7': '4K7',
        '6K8': '6K8', '10K': '10K', '15K': '15K', '22K': '22K', '47K': '47K', '68K': '68K', '100K': '100K'}


class Kit:
    """parts at (x, y) on the grid of draw.py; way = direction of the first net's pin"""
    def __init__(self, sh):
        self.sh = sh

    def res(self, ref, a, b, val, x, y, way='u', side=None, dnp=False):
        self.sh.part2(V1 + 'R', ref, x, y, {1: a, 2: b}, way, side, value=RVAL[val], dnp=dnp,
                      fields={'Footprint': PFP + 'R_0603_1608Metric', 'MPN': 'RC0603FR-07' + val + 'L'})

    def res_audio(self, ref, a, b, x, y, way='l'):
        self.sh.part2(V1 + 'R', ref, x, y, {1: a, 2: b}, way, value='100R 0.1%',
                      fields={'Footprint': PFP + 'R_0805_2012Metric', 'MPN': 'RT0805BRD07100RL'})

    def cap(self, ref, a, val, x, y, way='u', b='GND'):
        text, size, mpn = CAPS[val]
        self.sh.part2(V1 + 'C', ref, x, y, {1: a, 2: b}, way, value=text, fields={'Footprint': PFP + CFP[size], 'MPN': mpn})

    def film(self, ref, a, b, x, y):
        self.sh.part2(V1 + 'C', ref, x, y, {1: a, 2: b}, 'l', value='4.7uF/50V film',
                      fields={'Footprint': PFP + 'C_Rect_L7.2mm_W7.2mm_P5.00mm_FKS2_FKP2_MKS2_MKP2',
                              'MPN': 'WIMA MKS2, 4.7uF 50V, 5 mm pitch'})

    def elec(self, ref, plus, minus, val, x, y):
        text, fp, mpn = {'220u': ('220uF/25V', 'CAP-TH-D8mmP3.5mm', 'Panasonic FR, 220uF 25V, 8 mm'),
                         '47u': ('47uF/25V', 'CAP-TH-D6.3mmP2.5mm', 'Panasonic FR, 47uF 25V')}[val]
        self.sh.part2(V1 + 'CP1', ref, x, y, {1: plus, 2: minus}, value=text, fields={'Footprint': VFP + fp, 'MPN': mpn})

    def bead(self, ref, a, b, x, y):
        self.sh.part2('OHDSP_Discretes:FerriteBead', ref, x, y, {1: a, 2: b}, 'l', value='600R@100MHz', fields={'MPN': 'BLM18AG601SN1D (Murata)'})

    def tp(self, ref, net, x, y):
        self.sh.ic(V1 + 'CONN_1', ref, x, y, {1: net}, (x + 5, y - .8), value='TP ' + net, fields={'Footprint': VFP + 'TP-1mm'})

    def ladder(self, caps, x, y, top, bot, step=14, h=8):
        """capacitors [(ref, value)] between two supply lines, as on V1. Negative supplies are the lower line."""
        neg = top == 'GND'
        for i, (ref, v) in enumerate(caps):
            self.cap(ref, bot if neg else top, v, x + i * step, y + h / 2, 'd' if neg else 'u')
        e = x + step * (len(caps) - 1)
        if e > x:
            self.sh.w((x, y), (e, y)); self.sh.w((x, y + h), (e, y + h))
        if neg:
            self.sh.w((x, y), (x - 4, y)); self.sh.gnd(x - 4, y); self.sh.down(bot, x, y + h)
        else:
            self.sh.up(top, x, y); self.sh.gnd(x, y + h)

    def mcu(self, ref, c, n, x, y, caps, swd, value='STM32G0B1CET6'):
        """STM32 with its supply capacitors Cn..Cn+3 at `caps`, reset capacitor and 10-pin SWD header at `swd`"""
        s, sh = n // 100, self.sh
        c = {**{p: 'NC' for p in range(1, 49)}, **{4: '+3V3', 5: '+3V3', 6: '+3V3', 7: 'GND'}, **c}
        rst, dio, clk = (f'{ref}_{t}' for t in ('NRST', 'SWDIO', 'SWCLK'))
        c.update({10: rst, 35: dio, 36: clk})
        sh.ic('OHDSP_IC_MCUs:STM32G0B1CETx', ref, x, y, c, (x - 18, y - 39), value=value)
        sh.w(f'{ref}.4', (x, y - 40), (x + 2, None), f'{ref}.6'); sh.up('+3V3', x, y - 40)
        sh.w(f'{ref}.5', (x - 25, None), (None, y - 34)); sh.up('+3V3', x - 25, y - 34)
        sh.w(f'{ref}.7', (x, y + 40)); sh.gnd(x, y + 40)
        self.ladder([(f'C{n+i}', v) for i, v in enumerate(('10u', '100n', '100n', '1u'))], *caps, '+3V3', 'GND')
        self.cap(f'C{n+4}', rst, '100n', x - 50, y - 19)
        sh.w(f'{ref}.10', (x - 50, None), (None, y - 23)); sh.gnd(x - 50, y - 15); sh.name(rst, x - 49, y - 24)
        for q, t in ((35, dio), (36, clk)):
            sh.w(f'{ref}.{q}', (x + 46, None)); sh.name(t, x + 46, sh.at(ref, q)[1], 'l')
        j, (a, b) = f'J{s}01', swd
        sh.ic(V1 + 'CONN_02X05', j, a, b, {1: '+3V3', 2: dio, 3: 'GND', 4: clk, 5: 'GND', 6: 'NC', 7: 'NC', 8: 'NC', 9: 'GND', 10: rst},
              value=f'{ref} SWD', fields={'Footprint': 'OHDSP-Electromech:PinHeader_2x05_P1.27mm_Vertical_SMD', 'MPN': 'FTSH-105-01-L-DV-K-A (Samtec)'})
        sh.w(f'{j}.1', (a - 8, None), (None, b - 6)); sh.up('+3V3', a - 8, b - 6)
        for q in (3, 5, 9):
            sh.w(f'{j}.{q}', (a - 8, None))
        sh.w((a - 8, b - 2), (a - 8, b + 6)); sh.gnd(a - 8, b + 6)
        for q, t in ((2, dio), (4, clk), (10, rst)):
            sh.w(f'{j}.{q}', (a + 16, None)); sh.name(t, a + 16, sh.at(j, q)[1], 'l')


STACKED = {'4': '2', '11': '9', '20': '18', '27': '25', '22': '7', '23': '6'}     # PGA4311 pins drawn on top of another pin


def audio_sheet(name, page, a, b, sdi, sdo):
    """One PGA4311 with the + and - legs of two channels. Both legs of a channel are in the same chip."""
    n = page * 100
    glob = {f'{io}{c}{l}' for io in ('IN', 'AO') for c in (a, b) for l in 'PN'} | {'PGA_SCLK', 'PGA_CSN', 'PGA_MUTEN', sdi, sdo}
    sh = new_drawing(name, power_nets=RAILS, global_nets=glob, paper='A4')
    k = Kit(sh)
    sh.say(f'Volume, Channels {a} and {b}', 16, 16, 3)
    sh.say('Film capacitors remove the DC offset of the DAC: 3.4 Hz corner with the 10K input of the PGA4311.', 16, 21)
    sh.say('VD+ must stay within 0.3 V of VA+, so it comes from +5VA through 10R (1 mA max). ZCEN high = zero-crossing changes.', 16, 24)
    vd, u, x, y = f'VD_{page}', f'U{n+1}', 100, 66
    legs = [(f'{a}P', 3, 5), (f'{b}P', 26, 24), (f'{a}N', 10, 8), (f'{b}N', 19, 21)]          # chip channels 1-4
    c = {1: 'PGA_MUTEN', 2: 'GND', 6: '-5VA', 7: '+5VA', 9: 'GND', 12: vd, 13: sdi, 14: 'PGA_CSN', 15: 'PGA_SCLK', 16: sdo,
         17: 'GND', 18: 'GND', 25: 'GND', 28: vd}
    for leg, i, o in legs:
        c.update({i: f'VIN{leg}', o: f'AO{leg}'})
    sh.ic('OHDSP_IC_Audio:PGA4311', u, x, y, c, (x + 4, y - 28), value='PGA4311UA')
    for p, q in STACKED.items():
        sh.expected[u, p] = c[int(q)]
    for i, (leg, pi, po) in enumerate(legs):
        yy = sh.at(u, pi)[1]
        k.film(f'C{n+1+i}', f'IN{leg}', f'VIN{leg}', 56, yy)
        sh.port(f'IN{leg}', 44, yy, 'l'); sh.w((44, yy), f'C{n+1+i}.1'); sh.w(f'C{n+1+i}.2', f'{u}.{pi}'); sh.name(f'VIN{leg}', 74, yy)
        sh.w(f'{u}.{po}', (116, None)); sh.port(f'AO{leg}', 116, sh.at(u, po)[1])
    for q, net in ((15, 'PGA_SCLK'), (13, sdi), (14, 'PGA_CSN'), (1, 'PGA_MUTEN')):
        sh.w(f'{u}.{q}', (84, None)); sh.port(net, 84, sh.at(u, q)[1], 'l')
    sh.w(f'{u}.28', (66, None)); sh.name(vd, 66, sh.at(u, 28)[1])
    sh.w(f'{u}.16', (116, None)); sh.port(sdo, 116, y)
    for q in (2, 25, 9, 18):
        sh.w(f'{u}.{q}', (87, None))
    sh.w((87, y - 14), (87, y + 27)); sh.gnd(87, y + 27)
    sh.w(f'{u}.17', (None, y + 27)); sh.gnd(102, y + 27); sh.down('-5VA', 98, y + 24)
    sh.up('+5VA', 98, y - 24)
    # digital supply of the chip
    sh.w(f'{u}.12', (None, 34), (140, None)); sh.name(vd, 104, 34)
    k.cap(f'C{n+17}', vd, '100n', 116, 38); k.cap(f'C{n+18}', vd, '1u', 130, 38)
    sh.w((116, 42), (130, 42)); sh.gnd(116, 42)
    k.res(f'R{n+1}', '+5VA', vd, '10R', 147, 34, 'r'); sh.w((140, 34), (142, 34)); sh.w((152, 34), (156, 34)); sh.up('+5VA', 156, 34); sh.pflag(138, 34)
    k.ladder([(f'C{n+11}', '100n'), (f'C{n+12}', '100n'), (f'C{n+13}', '10u')], 24, 112, '+5VA', 'GND')
    k.ladder([(f'C{n+14}', '100n'), (f'C{n+15}', '100n'), (f'C{n+16}', '10u')], 84, 112, 'GND', '-5VA')
    sh.say(f'Supply capacitors, close to {u}', 24, 104)
    finish(sh, name)
