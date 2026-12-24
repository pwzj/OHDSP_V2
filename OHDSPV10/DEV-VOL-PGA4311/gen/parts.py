"""Parts shared by this board's sheet scripts. Every sheet script starts with: from parts import *"""
from common import new_sheet, finish, lib   # noqa: F401  (re-exported)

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
    def __init__(self, sh):
        self.sh = sh

    def res(self, ref, a, b, val, dnp=False):
        self.sh.part(V1 + 'R', ref, 0, 0, {1: a, 2: b}, value=RVAL[val], dnp=dnp,
                     fields={'Footprint': PFP + 'R_0603_1608Metric', 'MPN': 'RC0603FR-07' + val + 'L'})

    def res_audio(self, ref, a, b):
        self.sh.part(V1 + 'R', ref, 0, 0, {1: a, 2: b}, value='100R 0.1%',
                     fields={'Footprint': PFP + 'R_0805_2012Metric', 'MPN': 'RT0805BRD07100RL'})

    def cap(self, ref, a, val, b='GND', near=None):
        text, size, mpn = CAPS[val]
        self.sh.part(V1 + 'C', ref, 0, 0, {1: a, 2: b}, value=text, near=near, fields={'Footprint': PFP + CFP[size], 'MPN': mpn})

    def film(self, ref, a, b):
        self.sh.part(V1 + 'C', ref, 0, 0, {1: a, 2: b}, value='4.7uF/50V film',
                     fields={'Footprint': PFP + 'C_Rect_L7.2mm_W7.2mm_P5.00mm_FKS2_FKP2_MKS2_MKP2',
                             'MPN': 'WIMA MKS2, 4.7uF 50V, 5 mm pitch'})

    def elec(self, ref, plus, minus, val, near=None):
        text, fp, mpn = {'220u': ('220uF/25V', 'CAP-TH-D8mmP3.5mm', 'Panasonic FR, 220uF 25V, 8 mm'),
                         '47u': ('47uF/25V', 'CAP-TH-D6.3mmP2.5mm', 'Panasonic FR, 47uF 25V')}[val]
        self.sh.part(V1 + 'CP1', ref, 0, 0, {1: plus, 2: minus}, value=text, near=near, fields={'Footprint': VFP + fp, 'MPN': mpn})

    def bead(self, ref, a, b):
        self.sh.part('OHDSP_Discretes:FerriteBead', ref, 0, 0, {1: a, 2: b}, value='600R@100MHz', fields={'MPN': 'BLM18AG601SN1D (Murata)'})

    def tp(self, ref, net):
        self.sh.part(V1 + 'CONN_1', ref, 0, 0, {1: net}, value='TP ' + net, fields={'Footprint': VFP + 'TP-1mm'})

    def led(self, n, drive, colour, gnd='GND'):
        self.res(f'R{n}', drive, f'D{n}_A', '1K')
        self.sh.part(V1 + 'LED', f'D{n}', 0, 0, {1: f'D{n}_A', 2: gnd}, value=colour,
                     fields={'Footprint': VFP + 'SMD-0603-LED', 'MPN': f'{colour} 0603 LED'})

    def mcu(self, ref, c, n, value='STM32G0B1CET6'):
        """STM32 with its supply capacitors Cn..Cn+3, reset capacitor and 10-pin SWD header"""
        s = n // 100
        c = {**{p: 'NC' for p in range(1, 49)}, **{4: '+3V3', 5: '+3V3', 6: '+3V3', 7: 'GND'}, **c}
        rst, dio, clk = (f'{ref}_{x}' for x in ('NRST', 'SWDIO', 'SWCLK'))
        c.update({10: rst, 35: dio, 36: clk})
        self.sh.part('OHDSP_IC_MCUs:STM32G0B1CETx', ref, 0, 0, c, value=value)
        for i, v in enumerate(('10u', '100n', '100n', '1u')):
            self.cap(f'C{n+i}', '+3V3', v, near=ref)
        self.cap(f'C{n+4}', rst, '100n')
        self.sh.part(V1 + 'CONN_02X05', f'J{s}01', 0, 0, {1: '+3V3', 2: dio, 3: 'GND', 4: clk, 5: 'GND', 6: 'NC', 7: 'NC', 8: 'NC',
                     9: 'GND', 10: rst}, value=f'{ref} SWD',
                     fields={'Footprint': 'OHDSP-Electromech:PinHeader_2x05_P1.27mm_Vertical_SMD', 'MPN': 'FTSH-105-01-L-DV-K-A (Samtec)'})


STACKED = {'4': '2', '11': '9', '20': '18', '27': '25', '22': '7', '23': '6'}     # PGA4311 pins drawn on top of another pin


def audio_sheet(name, page, a, b, sdi, sdo):
    """One PGA4311 with the + and - legs of two channels. Both legs of a channel are in the same chip."""
    n = page * 100
    glob = {f'{io}{c}{l}' for io in ('IN', 'AO') for c in (a, b) for l in 'PN'} | {'PGA_SCLK', 'PGA_CSN', 'PGA_MUTEN', sdi, sdo}
    sh = new_sheet(name, power_nets=RAILS, global_nets=glob)
    k = Kit(sh)
    sh.text(f'VOLUME, CHANNELS {a} AND {b}', 20, 15, 3)
    sh.text('Film capacitors remove the DC offset of the DAC: 3.4 Hz corner with the 10K input of the PGA4311.', 0, -13, 1.5)
    sh.text('VD+ must stay within 0.3 V of VA+, so it comes from +5VA through 10R (1 mA max). ZCEN high = zero-crossing changes.', 0, -10, 1.5)
    vd, u = f'VD_{page}', f'U{n+1}'
    legs = [(f'{a}P', 3, 5), (f'{b}P', 26, 24), (f'{a}N', 10, 8), (f'{b}N', 19, 21)]          # chip channels 1-4
    c = {1: 'PGA_MUTEN', 2: 'GND', 6: '-5VA', 7: '+5VA', 9: 'GND', 12: vd, 13: sdi, 14: 'PGA_CSN', 15: 'PGA_SCLK', 16: sdo,
         17: 'GND', 18: 'GND', 25: 'GND', 28: vd}
    for leg, i, o in legs:
        c.update({i: f'VIN{leg}', o: f'AO{leg}'})
    sh.part('OHDSP_IC_Audio:PGA4311', u, 0, 0, c, value='PGA4311UA')
    for p, q in STACKED.items():
        sh.expected[u, p] = c[int(q)]
    for i, (leg, _, _) in enumerate(legs):
        k.film(f'C{n+1+i}', f'IN{leg}', f'VIN{leg}')
    for i, (net, v) in enumerate((('+5VA', '100n'), ('+5VA', '100n'), ('+5VA', '10u'), ('-5VA', '100n'), ('-5VA', '100n'), ('-5VA', '10u'))):
        k.cap(f'C{n+11+i}', net, v, near=u)
    k.res(f'R{n+1}', '+5VA', vd, '10R')
    k.cap(f'C{n+17}', vd, '100n', near=u); k.cap(f'C{n+18}', vd, '1u', near=u)
    sh.pwr_flag(vd)
    finish(sh, name)
