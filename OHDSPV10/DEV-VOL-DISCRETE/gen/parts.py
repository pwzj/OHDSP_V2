"""Parts shared by this board's sheet scripts. Every sheet script starts with: from parts import *"""
from common import new_sheet, new_drawing, finish, lib   # noqa: F401  (re-exported)

V1, PFP, VFP, ICF = 'OHDSP_V1_Symbols:', 'OHDSP-Passives:', 'OHDSP-V1-Footprints:', 'OHDSP-ICs-Semis:'
RAILS = {'GND', '+9VA', '-9VA', '+5VA', '-5VA', '+5VD', '+3V3'}
CAPS = {   # value -> (printed value, package, MPN)
    '47p':  ('47pF/50V C0G', '0603', 'CC0603JRNPO9BN470'),
    '220p': ('220pF/50V C0G', '0603', 'CC0603JRNPO9BN221'),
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

    def res_prec(self, ref, a, b, ohms, x, y, way='u', size='0805'):
        """0.1 %, 25 ppm thin film. The value is printed without the tolerance; a note on the sheet gives it"""
        k = ohms / 1000
        val = f'{ohms:g}R' if k < 1 else (f'{k:g}K' if k == int(k) else f'{k:g}'.replace('.', 'K'))
        metric = {'0603': '1608', '0805': '2012'}[size]
        self.sh.part2(V1 + 'R', ref, x, y, {1: a, 2: b}, way, value=val,
                      fields={'Footprint': PFP + f'R_{size}_{metric}Metric', 'MPN': f'RT{size}BRD07{val}L', 'Tolerance': '0.1%'})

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


OPA, SW, LATCH = 'OHDSP_IC_Audio:', 'OHDSP_IC_Audio:ADG1434', 'OHDSP_IC_Interface:74HCT595'
SW_PINS = ((1, 2, 3, 4), (10, 9, 8, 7), (11, 12, 13, 14), (20, 19, 18, 17))      # ADG1434 units 1-4: IN, SA, D, SB
OP_PINS = ((3, 2, 1), (5, 6, 7))                                                # dual op-amp units 1-2: +, -, out


def channel_sheet(name, page, ch, sdi, sdo):
    """One differential channel: + leg on the upper row, - leg on the lower row, latches and supplies below."""
    import values as V
    n = page * 100
    P, N = f'{ch}P', f'{ch}N'
    lf, lc = f'LATCH_F{ch}', f'LATCH_C{ch}'
    glob = {f'{a}{l}' for a in ('IN', 'BUF', 'AO') for l in (P, N)} | {'VOL_SCLK', 'VOL_MUTEN', lf, lc, sdi, sdo}
    sh = new_drawing(name, power_nets=RAILS, global_nets=glob)
    k = Kit(sh)
    sh.say(f'Volume, Channel {ch}', 16, 16, 3)
    sh.say('Each switch joins its resistor to the virtual ground of the op-amp (A) or to GND (B), so it never sees more than a few millivolts of signal.', 16, 21)
    sh.say('Both legs of a bit share one ADG1434. All coarse switches at B = mute. Volume resistors are 0.1 %, 25 ppm thin film.', 16, 24)

    def amp(ref, part, unit, x, y, plus, minus, out, flip):
        a, b, c = OP_PINS[unit - 1]
        sh.ic(OPA + part, ref, x, y, {a: plus, b: minus, c: out}, (x - 2, y - 6 if flip else y - 5), 'mx' if flip else 0, unit=unit, value=part)
        return [sh.at(ref, p) for p in (a, b, c)]

    def stage(leg, li, x0, y0, src, out, bits, rvals, fixed, chips, u, part_unit, r0, rf, cf):
        """resistors and switches under the line at y0, summing amplifier at the right. Returns x of the output line."""
        vg = f'VG{"F" if fixed else "C"}{leg}'
        xs = [x0 + 14 * i for i in range(len(rvals))]
        yv, yg = y0 + 20, y0 + 23
        r = r0
        if fixed:
            k.res_prec(f'R{r}', src, vg, fixed, x0 - 14, y0 + 5)
            sh.w((x0 - 14, y0 + 10), (x0 - 14, yv)); sh.w((x0 - 14, y0), (xs[0], y0)); r += 1
        for i, (x, v) in enumerate(zip(xs, rvals)):
            q, unit = f'U{chips + i // 2}', ((1, 2), (4, 3))[i % 2][li]        # + leg on one end of the chip, - leg on the other
            pi, pa, pd, pb = SW_PINS[unit - 1]
            sh.ic(SW, q, x, y0 + 14, {pi: f'{bits}{i+1}', pa: vg, pd: f'{bits}{i+1}_{leg}_R', pb: 'GND'}, (x + 2, y0 + 10.5), unit=unit, value='ADG1434', show_value=False)
            k.res_prec(f'R{r + i}', src, f'{bits}{i+1}_{leg}_R', v, x, y0 + 5)
            sh.w(f'{q}.{pi}', (x - 9, None)); sh.name(f'{bits}{i+1}', x - 9, y0 + 14)
            sh.w(f'{q}.{pa}', (None, yv)); sh.w(f'{q}.{pb}', (None, yg))
        sh.w((xs[0], y0), (xs[-1], y0)); sh.w((xs[0] + 2, yg), (xs[-1] + 2, yg)); sh.gnd(xs[-1] + 2, yg)
        xo = xs[-1] + 17
        a, b, o = amp(u, 'OPA1612', li + 1, xo, y0 + 22, 'GND', vg, out, True)
        sh.w((x0 - 14 if fixed else xs[0] - 2, yv), b); sh.name(vg, xs[-1] + 3, yv)
        sh.w(a, (None, y0 + 28)); sh.gnd(a[0], y0 + 28)
        k.res_prec(f'R{rf}', vg, out, V.RF, xo, y0 + 14, 'l'); k.cap(f'C{cf}', vg, '220p', xo, y0 + 9, 'l', out)
        sh.w((xo - 8, yv), (xo - 8, y0 + 9), f'C{cf}.1'); sh.w((xo - 8, y0 + 14), f'R{rf}.1')
        sh.w(o, (xo + 12, None), (None, y0 + 9), f'C{cf}.2'); sh.w(f'R{rf}.2', (xo + 12, None))
        return xo + 12

    for li, (leg, y0) in enumerate(((P, 40), (N, 84))):
        q = n + 1 + 20 * li
        sh.say(('+' if li == 0 else '-') + ' leg: input buffer', 20, y0 - 8)
        sh.say('Fine: 0 to -9.5 dB in 0.5 dB steps', 86, y0 - 4); sh.say('Coarse: 0 to -50 dB in 10 dB steps', 196, y0 - 4)
        yi = y0 - 2
        k.film(f'C{n+1+li}', f'IN{leg}', f'VIN{leg}', 28, yi)
        sh.port(f'IN{leg}', 22, yi, 'l'); sh.w((22, yi), f'C{n+1+li}.1'); sh.w(f'C{n+1+li}.2', (50, None)); sh.name(f'VIN{leg}', 42, yi)
        k.res(f'R{q+15}', f'VIN{leg}', 'GND', '100K', 38, yi + 9); sh.w((38, yi), (38, yi + 4)); sh.gnd(38, yi + 14)
        a, b, o = amp(f'U{n+1}', 'OPA1656', li + 1, 56, y0, f'VIN{leg}', f'BUF{leg}', f'BUF{leg}', False)
        sh.w(b, (48, None), (None, y0 + 8), (64, None), (None, y0)); sh.w(o, (72, y0))
        sh.w((66, y0), (66, y0 - 6)); sh.port(f'BUF{leg}', 66, y0 - 6)
        x = stage(leg, li, 86, y0, f'BUF{leg}', f'MID{leg}', 'A', V.FINE, V.FINE0, n + 4, f'U{n+2}', None, q, q + 13, n + 3 + 2 * li)
        sh.w((x, y0 + 9), (x, y0), (196, y0)); sh.name(f'MID{leg}', x + 1, y0)
        x = stage(leg, li, 196, y0, f'MID{leg}', f'AO{leg}', 'B', V.COARSE, None, n + 7, f'U{n+3}', None, q + 7, q + 14, n + 4 + 2 * li)
        sh.w((x, y0 + 22), (x + 3, None)); sh.port(f'AO{leg}', x + 3, y0 + 22)

    # ---- latches. QA-QF = bit 1-6, sent last bit first
    vl = f'VL{ch}'
    sh.say('Volume latches', 18, 122)
    sh.say('The coarse latch follows the fine latch: 0.2 us later when turning down, 0.45 us later when turning up.', 18, 126)
    for u, x, bits, si, so, lat, oe in ((n + 10, 46, 'A', sdi, f'QS{ch}', lf, 'GND'), (n + 11, 102, 'B', f'QS{ch}', sdo, lc, f'OEN{ch}')):
        c = {o: f'{bits}{i+1}' for i, o in enumerate((15, 1, 2, 3, 4, 5))}
        c.update({6: 'NC', 7: 'NC', 8: 'GND', 9: so, 10: vl, 11: 'VOL_SCLK', 12: lat, 13: oe, 14: si, 16: vl})
        sh.ic(LATCH, f'U{u}', x, 150, c, (x + 2, 134), value='74HCT595PW')
        sh.w(f'U{u}.16', (None, 136), (x - 14, None)); sh.name(vl, x - 14, 136)
        sh.w(f'U{u}.10', (x - 13, None)); sh.name(vl, x - 13, 148)
        sh.gnd(x, 164)
        for p, net in ((11, 'VOL_SCLK'), (12, lat)):
            sh.w(f'U{u}.{p}', (x - 14, None)); sh.port(net, x - 14, sh.at(f'U{u}', p)[1], 'l')
        for i in range(6):
            sh.name(f'{bits}{i+1}', *((60, 142 + 2 * i, 'l') if bits == 'A' else (x + 9, 142 + 2 * i)))
    sh.w(f'U{n+10}.14', (32, None)); sh.port(sdi, 32, 142, 'l'); sh.w(f'U{n+10}.13', (36, None), (None, 164)); sh.gnd(36, 164)
    for p in (15, 1, 2, 3, 4, 5):
        sh.w(f'U{n+10}.{p}', (60, None))
    sh.w(f'U{n+10}.9', (68, None), (None, 142), f'U{n+11}.14'); sh.name(f'QS{ch}', 56, 160)
    sh.w(f'U{n+11}.13', (88, None)); sh.name(f'OEN{ch}', 88, 154)
    for i, p in enumerate((15, 1, 2, 3, 4, 5)):
        x = 118 + 6 * (5 - i)
        k.res(f'R{n+41+i}', f'B{i+1}', 'GND', '10K', x, 162); sh.w(f'U{n+11}.{p}', (x, None), (None, 157))
    sh.w((118, 167), (148, 167)); sh.gnd(148, 167)
    sh.w(f'U{n+11}.9', (112, None), (None, 172), (116, None)); sh.port(sdo, 116, 172)

    # ---- output enable and latch supply
    sh.say('VOL_MUTEN low (also with the controller in reset) turns', 18, 173)
    sh.say(f'the coarse latch off. R{n+41}-R{n+46} then hold it at mute.', 18, 176)
    q = f'Q{n+1}'
    sh.ic(V1 + 'FET-N-GSD', q, 52, 198, {1: 'VOL_MUTEN', 2: 'GND', 3: f'OEN{ch}'}, (59, 197), 'mx', value='AO3400A', fields={'Footprint': ICF + 'SOT-23-3', 'MPN': 'AO3400A (AOS)'})
    g, s, d = (sh.at(q, p) for p in (1, 2, 3))
    sh.w(g, (32, None)); sh.port('VOL_MUTEN', 32, g[1], 'l'); sh.w(s, (None, 206)); sh.gnd(s[0], 206)
    k.res(f'R{n+47}', f'OEN{ch}', vl, '10K', 64, 187, 'd'); sh.w(d, (None, 192), (64, None)); sh.w((64, 192), (72, 192)); sh.name(f'OEN{ch}', 72, 192, 'l')
    sh.w((64, 182), (72, 182)); sh.name(vl, 72, 182, 'l')
    sh.say('Latch supply', 94, 186)
    k.res(f'R{n+48}', '+5VA', vl, '10R', 96, 192, 'l'); sh.w((88, 192), (91, 192)); sh.up('+5VA', 88, 192); sh.w((101, 192), (142, 192)); sh.name(vl, 102, 192)
    for i, v in enumerate(('100n', '100n', '1u')):
        k.cap(f'C{n+41+i}', vl, v, 110 + 14 * i, 198); sh.w((110 + 14 * i, 192), (110 + 14 * i, 194))
    sh.w((110, 202), (138, 202)); sh.gnd(110, 202); sh.pflag(142, 192)

    # ---- supplies of the switches and op-amps
    sh.say('Supplies: one pair of 100 nF at every chip', 170, 122)
    for i in range(9):
        x, u = 176 + 16 * i, f'U{n+1+i}'
        if i < 3:
            part = 'OPA1656' if i == 0 else 'OPA1612'
            sh.ic(OPA + part, u, x + 2, 140, {8: '+5VA', 4: '-5VA'}, (x + 3, 138), unit=3, value=part)
            sh.w(f'{u}.8', (None, 131)); sh.w(f'{u}.4', (None, 152))
        else:
            sh.ic(SW, u, x, 140, {16: '+5VA', 5: '-5VA', 6: 'GND', 15: 'NC'}, (x + 5, 138), unit=5, value='ADG1434')
            sh.w(f'{u}.16', (None, 131)); sh.w(f'{u}.5', (None, 152)); sh.w(f'{u}.6', (None, 149))
    sh.w((176, 131), (304, 131)); sh.up('+5VA', 176, 131); sh.w((176, 152), (302, 152)); sh.down('-5VA', 176, 152)
    sh.w((226, 149), (314, 149)); sh.gnd(314, 149)
    caps = ['100n'] * 9 + ['10u', '10u']
    k.ladder([(f'C{n+11+i}', v) for i, v in enumerate(caps)], 168, 164, '+5VA', 'GND')
    k.ladder([(f'C{n+25+i}', v) for i, v in enumerate(caps)], 168, 184, 'GND', '-5VA')
    finish(sh, name)
