"""Writes the simulation schematic of one leg, its symbol library and the SPICE models into ../Simulation.
Overwrites those files. Run: python gen/make_sim.py"""
import json, os, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'Simulation')
PGA = os.path.join(HERE, '..', '..', 'DEV-VOL-PGA4311', 'gen'); LIBS = os.path.join(HERE, '..', '..', '..', 'kicad-libs-v10')
sys.path[:0] = [HERE, PGA]
from sx import Q, dumps
import schgen
from schgen import Lib, Sheet
import values as V

N = 'VOL-DISCRETE-Leg'
UID = lambda s: str(uuid.uuid5(uuid.UUID('6f1d2f5e-3b1a-4d5c-9d5e-52c1a0f7e811'), s))
_n = [0]
def _uid():
    _n[0] += 1
    return Q(UID(str(_n[0])))
schgen.uid = _uid

# ------------------------------------------------------------------ SPICE models
def models():
    t = V.table()
    ctl = []
    for k in range(12):
        b = [(f if k < 6 else c) >> (k % 6) & 1 for f, c in t]
        pts = ','.join(f'{n},{v}' for n, v in enumerate(b))
        c = 'sel' if k < 6 else 'selc'
        o = ('A' if k < 6 else 'B') + str(k % 6 + 1)
        ctl.append(f'Bp{o} p{o} 0 V=pwl(V(n0),{pts})\nBq{o} q{o} 0 V=pwl(V(n1),{pts})\n'
                   f'B{o} {o} 0 V=3.3*(V(p{o})*(1-V({c}))+V(q{o})*V({c}))')
    outs = ' '.join(f'{s}{i}' for s in 'AB' for i in range(1, 7))
    return f'''* Models for the discrete volume control, one leg. Written by gen/make_sim.py.
* These are our own models built from data sheet figures, not the manufacturers' models.

* ---- ADG1434 quad SPDT at +/-5 V, 25 C (Analog Devices data sheet rev C, table 3, typical)
* on resistance 7 ohm, flatness 1.5 ohm over +/-4.5 V, transition 315 ns, break-before-make about 90 ns,
* charge injection 10 pC, CS(off) 18 pF, CD+CS(on) 80 pF, off isolation -70 dB at 1 MHz.
* RK1, RK2: assumed shape of the on-resistance change with voltage, steeper than the flatness figure near 0 V.
.param RONSW=7 RK1=0.5 RK2=0.1 QINJ=10p
* KQ, KT: charge and delay of one switch relative to typical, for mismatch runs
.subckt SPDT in sa d sb params: KQ=1 KT=1
Bin c0 0 V=1/(1+exp(-(V(in)-1.4)/0.05))
Rt c0 c 1k
Ct c 0 {{394p*KT}}
* The ngspice S switch is always open in .ac and .noise, so the contacts are formulas. V(nz) adds their thermal noise.
Rnz nz 0 1k
Rnz2 nz2 0 1k
Bsa d sa I=(V(d)-V(sa)+V(nz)*sqrt(RONSW/1000))*(5e-12+1/(1+exp((0.55-V(c))/0.005))/(RONSW+RK1*V(d)+RK2*V(d)*V(d)))
Bsb d sb I=(V(d)-V(sb)+V(nz2)*sqrt(RONSW/1000))*(5e-12+1/(1+exp((V(c)-0.45)/0.005))/(RONSW+RK1*V(d)+RK2*V(d)*V(d)))
Csa sa 0 18p
Csb sb 0 18p
Cd d 0 44p
Cia d sa 1p
Cib d sb 1p
Bq q 0 V=1/(1+exp(-(V(c)-0.5)/0.03))
Cqa q sa {{QINJ*KQ}}
Cqb q sb {{QINJ*KQ}}
.ends

.subckt ADG1434 in1 s1a d1 s1b vss gnd s2b d2 s2a in2 in3 s3a d3 s3b vdd s4b d4 s4a in4 params: KQ1=1 KQ2=1 KQ3=1 KQ4=1 KT1=1 KT2=1 KT3=1 KT4=1
X1 in1 s1a d1 s1b SPDT KQ={{KQ1}} KT={{KT1}}
X2 in2 s2a d2 s2b SPDT KQ={{KQ2}} KT={{KT2}}
X3 in3 s3a d3 s3b SPDT KQ={{KQ3}} KT={{KT3}}
X4 in4 s4a d4 s4b SPDT KQ={{KQ4}} KT={{KT4}}
Rv vdd vss 1meg
Rg gnd 0 1meg
.ends

* ---- linear op-amp: gain, two poles, output resistance, offset, bias current and noise. No clipping, slewing or distortion.
.subckt OPA_LIN inp inn vcc vee out params: A0=3e6 GBW=40meg FP2=80meg RO=10 VOS=100u IB=60n EN=1.1n IN=1.7p CIN=10p
Rne ne 0 1k
Rnp np 0 1k
Rnn nn 0 1k
Ene inp x ne 0 {{EN/4.07e-9}}
Vos x y {{VOS}}
Gnp inp 0 np 0 {{IN/4.07e-9}}
Gnn inn 0 nn 0 {{IN/4.07e-9}}
Ibp inp 0 {{IB}}
Ibn inn 0 {{IB}}
Cin inp inn {{CIN}}
Rin y inn 1e12
G1 0 a y inn 1m
R1 a 0 {{A0*1000}} noisy=0
C1 a 0 {{1m/(6.28319*GBW)}}
E2 b 0 a 0 1
R2 b c 1 noisy=0
C2 c 0 {{1/(6.28319*FP2)}}
E3 e 0 c 0 1
Ro e out {{RO}} noisy=0
Rs vcc vee 10k noisy=0
.ends

* OPA1656: 0.53 uV noise 20 Hz - 20 kHz (3.75 nV average), 6 fA, 20 MHz unity gain, 0.5 mV and 10 pA typical offset (TI SBOS901C)
.subckt OPA1656_1 inp inn vcc vee out
X inp inn vcc vee out OPA_LIN GBW=20meg FP2=50meg VOS=500u IB=10p EN=3.75n IN=6f CIN=9p
.ends
* OPA1612: 1.1 nV, 40 MHz, 100 uV and 60 nA typical (TI). Current noise 1.7 pA not confirmed from the data sheet.
.subckt OPA1612_1 inp inn vcc vee out
X inp inn vcc vee out OPA_LIN
.ends

* ---- controller: turns the volume code N0 (then N1 from time TSTEP, the coarse stage TDC later) into the 12 switch signals.
* code 0 = 0 dB, 1 = -0.5 dB ... 119 = -59.5 dB, 120 = mute
.subckt VOL_CODE {outs}
Vn0 n0 0 {{N0}}
Vn1 n1 0 {{N1}}
Vsel sel 0 PULSE(0 1 {{TSTEP}} 5n 5n 1000 2000)
Vselc selc 0 PULSE(0 1 {{TSTEP+TDC}} 5n 5n 1000 2000)
{chr(10).join(ctl)}
.ends
'''

# ------------------------------------------------------------------ symbols
def pin(t, x, y, r, name, num, ln=2.54):
    return f'(pin {t} line (at {x} {y} {r}) (length {ln}) (name "{name}" (effects (font (size 1.016 1.016)))) (number "{num}" (effects (font (size 1.016 1.016)))))'
def line(*p, w=0.1524):
    return '(polyline (pts ' + ' '.join(f'(xy {x} {y})' for x, y in p) + f') (stroke (width {w}) (type default)) (fill (type none)))'
def sym(name, ref, body, names=True):
    hide = '' if names else ' (hide yes)'
    props = ''.join(f'(property "{k}" "{v}" (at 0 0 0) {h} (effects (font (size 1.27 1.27))))' for k, v, h in
                    (('Reference', ref, ''), ('Value', name, ''), ('Footprint', '', '(hide yes)'), ('Datasheet', '', '(hide yes)'), ('Description', '', '(hide yes)')))
    return f'(symbol "{name}" (pin_names (offset 0.508){hide}) (exclude_from_sim no) (in_bom yes) (on_board yes) {props} {body} (embedded_fonts no))'
def box(x0, y0, x1, y1):
    return f'(rectangle (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.254) (type default)) (fill (type background)))'

def library():
    sw = ''
    for u, (i, a, d, b) in enumerate(((1, 2, 3, 4), (10, 9, 8, 7), (11, 12, 13, 14), (20, 19, 18, 17)), 1):
        sw += f'(symbol "ADG1434_{u}_1" {box(-5.08, 5.08, 5.08, -6.35)} {line((-5.08, 0), (-2.54, 0), (2.286, 2.286), w=0.254)} {line((5.08, 2.54), (2.54, 2.54))} {line((5.08, -2.54), (2.54, -2.54))}' + \
              pin('passive', -7.62, 0, 0, '', d) + pin('passive', 7.62, 2.54, 180, '', a) + pin('passive', 7.62, -2.54, 180, '', b) + pin('input', -7.62, -5.08, 0, 'IN', i) + ')'
    sw += f'(symbol "ADG1434_5_1" {box(-5.08, 5.08, 5.08, -5.08)}' + pin('power_in', 0, 7.62, 270, 'VDD', 16) + pin('power_in', -2.54, -7.62, 90, 'VSS', 5) + \
          pin('power_in', 2.54, -7.62, 90, 'GND', 6) + ')'
    op = f'(symbol "OPAMP_1_1" {line((-5.08, 5.08), (5.08, 0), (-5.08, -5.08), (-5.08, 5.08), w=0.254)}' + pin('input', -7.62, 2.54, 0, '+', 1) + \
         pin('input', -7.62, -2.54, 0, '-', 2) + pin('power_in', -2.54, 7.62, 270, '', 3, 3.81) + pin('power_in', -2.54, -7.62, 90, '', 4, 3.81) + pin('output', 7.62, 0, 180, '', 5) + ')'
    circ = '(circle (center 0 0) (radius 2.54) (stroke (width 0.254) (type default)) (fill (type background)))'
    vs = f'(symbol "VSRC_1_1" {circ} {line((-0.6, 1.4), (0.6, 1.4))} {line((0, 0.8), (0, 2))} {line((-0.6, -1.4), (0.6, -1.4))}' + pin('passive', 0, 5.08, 270, '', 1) + pin('passive', 0, -5.08, 90, '', 2) + ')'
    vc = f'(symbol "VOL_CODE_1_1" {box(-12.7, 17.78, 7.62, -15.24)}' + ''.join(
        pin('output', 10.16, 15.24 - 2.54 * k, 180, ('A' if k < 6 else 'B') + str(k % 6 + 1), k + 1) for k in range(12)) + ')'
    return '(kicad_symbol_lib (version 20251024) (generator "make_sim") ' + sym('ADG1434', 'U', sw) + sym('OPAMP', 'U', op) + sym('VSRC', 'V', vs, False) + sym('VOL_CODE', 'X', vc) + ')\n'

os.makedirs(OUT, exist_ok=True)
w = lambda n, s: open(os.path.join(OUT, n), 'w', encoding='utf8', newline='\n').write(s)
w('volume_models.lib', models())
w('VOL_Sim.kicad_sym', library())
STD, PWR = os.path.join(LIBS, 'OHDSP_V1_Converted', 'OHDSP_V1_Symbols.kicad_sym'), os.path.join(LIBS, 'OHDSP_PWR_V10', 'OHDSP_PWR_V10.kicad_sym')
rel = '${KIPRJMOD}/../../../kicad-libs-v10/'
w('sym-lib-table', '(sym_lib_table\n\t(version 7)\n' + ''.join(f'\t(lib (name "{n}") (type "KiCad") (uri "{u}") (options "") (descr ""))\n' for n, u in (
    ('VOL_Sim', '${KIPRJMOD}/VOL_Sim.kicad_sym'), ('OHDSP_V1_Symbols', rel + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym'), ('OHDSP_PWR_V10', rel + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym'))) + ')\n')

# ------------------------------------------------------------------ schematic
ROOT = UID('root')
sh = Sheet(Lib({'VOL_Sim': os.path.join(OUT, 'VOL_Sim.kicad_sym'), 'OHDSP_V1_Symbols': STD, 'OHDSP_PWR_V10': PWR}), N, '/' + ROOT, 'OHDSP_PWR_V10')

def put(lib, ref, x, y, value, sim, rot=0, unit=1, rp=None, vp=None, hidev=False):
    sh.symbol(lib, ref, x, y, value=value, fields=sim, rot=rot, unit=unit, show_value=not hidev)
    s = sh.items[-1]
    s[:] = [c for c in s if not (isinstance(c, list) and c[0] == 'pin')] + [['pin', Q(k), ['uuid', _uid()]] for k in sh.lib.pins(lib, unit)]
    for p in s:
        if isinstance(p, list) and p[0] == 'property' and p[1] in ('Reference', 'Value'):
            q = rp if p[1] == 'Reference' else vp
            if q: p[3] = ['at', schgen.f(x + q[0]), schgen.f(y + q[1]), 90 if rot == 90 else 0]

def eng(v):
    return f'{v/1000:g}k' if v >= 1000 else f'{v:g}'
def res(ref, x, y, v, rot=90):
    put('OHDSP_V1_Symbols:R', ref, x, y, eng(v), {'Sim.Device': 'R', 'Sim.Pins': '1=+ 2=-'}, rot, rp=(-6, -2.3) if rot else (2.2, -1.2), vp=(1.2, -2.3) if rot else (2.2, 1.4))
def cap(ref, x, y, v):
    put('OHDSP_V1_Symbols:C', ref, x, y, v, {'Sim.Device': 'C', 'Sim.Pins': '1=+ 2=-'}, 90, rp=(-6, -2.8), vp=(1.6, -2.8))
def sub(name, pins, **k):
    return {'Sim.Library': 'volume_models.lib', 'Sim.Name': name, 'Sim.Device': 'SUBCKT', 'Sim.Pins': pins}
def wire(*p):
    for a, b in zip(p, p[1:]): sh.wire(*a, *b)
def dot(*pts):
    for x, y in pts: sh.items.append(['junction', ['at', schgen.f(x), schgen.f(y)], ['diameter', '0'], ['color', '0', '0', '0', '0'], ['uuid', _uid()]])
def power(net, x, y, rot, dx, dy):
    sh.power(net, x, y, rot)
    next(p for p in sh.items[-1] if isinstance(p, list) and p[0] == 'property' and p[1] == 'Value')[3] = ['at', schgen.f(x + dx), schgen.f(y + dy), 0]
gnd = lambda x, y, dx=1.8, dy=1.3: power('GND', x, y, 0, dx, dy)
def flag(x, y):
    sh.flag(x, y); next(p for p in sh.items[-1] if isinstance(p, list) and p[0] == 'property' and p[1] == 'Value').append(['hide', 'yes'])
OPP = '1=inp 2=inn 3=vcc 4=vee 5=out'
SWP = '1=in1 2=s1a 3=d1 4=s1b 5=vss 6=gnd 7=s2b 8=d2 9=s2a 10=in2 11=in3 12=s3a 13=d3 14=s3b 16=vdd 17=s4b 18=d4 19=s4a 20=in4'
def amp(ref, x, y, part):
    put('VOL_Sim:OPAMP', ref, x, y, part, sub(part + '_1', OPP), rp=(1.6, -7), vp=(1.6, -4.8))
    power('+5VA', x - 2.54, y - 7.62, 0, -2.2, -4); power('-5VA', x - 2.54, y + 7.62, 180, -1.8, 1.5)

text = lambda s, x, y, z=1.6: sh.text(s, x, y, z)
text('One leg of the discrete volume control - simulation schematic', 15.24, 17.78, 3)
text('0 to -59.5 dB in 0.5 dB steps, plus mute. Every switch joins its resistor to the virtual ground or to GND, so the signal across it stays at a few mV.', 15.24, 24.13)
text('Input buffer', 78.74, 66.04, 2); text('Fine: 0 to -9.5 dB, 0.5 dB steps', 113.03, 41.91, 2); text('Coarse: 0 to -50 dB, 10 dB steps', 186.69, 41.91, 2)

# source and buffer
put('VOL_Sim:VSRC', 'V1', 22.86, 101.6, 'DAC', {'Sim.Device': 'V', 'Sim.Type': 'SIN', 'Sim.Pins': '1=+ 2=-', 'Sim.Params': 'dc=0 ampl=1.4 f=1k ac=1'}, rp=(3.8, -1), vp=(3.8, 1.5))
gnd(22.86, 106.68)
wire((22.86, 96.52), (22.86, 93.98), (27.94, 93.98)); res('R1', 34.29, 93.98, 340); wire((40.64, 93.98), (43.18, 93.98)); cap('C1', 48.26, 93.98, '4.7u')
wire((53.34, 93.98), (60.96, 93.98), (88.9, 93.98)); wire((60.96, 93.98), (60.96, 97.79)); dot((60.96, 93.98)); res('R2', 60.96, 104.14, 100e3, 0); gnd(60.96, 110.49)
amp('U1', 96.52, 96.52, 'OPA1656')
wire((104.14, 96.52), (106.68, 96.52), (111.76, 96.52)); dot((106.68, 96.52), (111.76, 96.52))
wire((106.68, 96.52), (106.68, 116.84), (86.36, 116.84), (86.36, 99.06), (88.9, 99.06))
sh.label('BUF', 107.95, 96.52, 0)

def stage(xb, fixed, rs, sw, refs, u, rf, cf, out, inp_y):
    rows = [66.04 + 15.24 * k for k in range(len(rs))]
    xs, xo = xb + 43.18, xb + 58.42
    ys = ([50.8] if fixed else []) + rows
    taps = sorted(set(ys + [inp_y]))
    for a, b in zip(taps, taps[1:]): wire((xb, a), (xb, b))
    dot(*[(xb, y) for y in taps[1:-1] if y != inp_y])
    sums = []
    if fixed:
        res(refs + '0', xb + 10.16, 50.8, fixed); wire((xb, 50.8), (xb + 3.81, 50.8)); wire((xb + 16.51, 50.8), (xs, 50.8)); sums.append(50.8)
    for k, (y, r) in enumerate(zip(rows, rs)):
        wire((xb, y), (xb + 3.81, y)); res(refs + str(k + 1), xb + 10.16, y, r); wire((xb + 16.51, y), (xb + 17.78, y))
        ref, unit, net = sw[k]
        put('VOL_Sim:ADG1434', ref, xb + 25.4, y, 'ADG1434', sub('ADG1434', SWP), unit=unit, rp=(-5, -6.4), hidev=True)
        wire((xb + 15.24, y + 5.08), (xb + 17.78, y + 5.08)); sh.label(net, xb + 15.24, y + 5.08, 180)
        gnd(xb + 33.02, y + 2.54)
        wire((xb + 33.02, y - 2.54), (xs, y - 2.54)); sums.append(y - 2.54)
    yo = 91.44; sums.append(yo + 20.32); sums = sorted(sums)
    for a, b in zip(sums, sums[1:]): wire((xs, a), (xs, b))
    dot(*[(xs, y) for y in sums[1:-1]])
    amp(u, xo, yo, 'OPA1612')
    gnd(xb + 45.72, yo - 2.54, -1.8, 3.8); wire((xb + 45.72, yo - 2.54), (xb + 50.8, yo - 2.54))
    x1, x2, y1, y2 = xb + 48.26, xb + 71.12, yo + 20.32, yo + 27.94
    wire((xs, y1), (x1, y1)); wire((x1, y1), (x1, yo + 2.54), (xb + 50.8, yo + 2.54)); dot((x1, y1))
    res(rf, xb + 59.69, y1, V.RF); wire((x1, y1), (xb + 53.34, y1)); wire((xb + 66.04, y1), (x2, y1)); dot((x2, y1))
    cap(cf, xb + 59.69, y2, '220p'); wire((x1, y1), (x1, y2), (xb + 54.61, y2)); wire((xb + 64.77, y2), (x2, y2), (x2, y1))
    wire((xo + 7.62, yo), (x2, yo)); wire((x2, yo), (x2, y1)); dot((x2, yo))
    sh.label(out, xo + 8.89, yo, 0)
    return x2, yo

sw = [(f'U{4 + k // 4}', k % 4 + 1, ('A' if k < 6 else 'B') + str(k % 6 + 1)) for k in range(12)]
x, y = stage(111.76, V.FINE0, V.FINE, sw[:6], 'R1', 'U2', 'R17', 'C2', 'MID', 96.52)
xb2 = 185.42
wire((x, y), (xb2, y))
x, y = stage(xb2, None, V.COARSE, sw[6:], 'R2', 'U3', 'R27', 'C3', 'STAGE', 91.44)
dot((xb2, 91.44))
wire((x, y), (264.16, y)); res('R3', 270.51, y, 100); wire((276.86, y), (289.56, y), (289.56, 97.79)); sh.label('OUT', 279.4, y, 0); res('R4', 289.56, 104.14, 10e3, 0); gnd(289.56, 110.49)
text('load', 292.1, 109.22, 1.27)

# controller, supplies
put('VOL_Sim:VOL_CODE', 'X1', 45.72, 200.66, 'VOL_CODE', sub('VOL_CODE', ' '.join(f'{k + 1}={"AB"[k // 6]}{k % 6 + 1}' for k in range(12))), rp=(-12.5, -19.3), vp=(-6, -19.3))
for k in range(12):
    yy = 185.42 + 2.54 * k
    wire((55.88, yy), (60.96, yy)); sh.label('AB'[k // 6] + str(k % 6 + 1), 60.96, yy, 0)
for i in range(3):
    xx = 101.6 + 22.86 * i
    put('VOL_Sim:ADG1434', f'U{4 + i}', xx, 200.66, 'ADG1434', sub('ADG1434', SWP), unit=5, rp=(5.6, -2), vp=(5.6, 0.4))
    power('+5VA', xx, 193.04, 0, -2.2, -4); power('-5VA', xx - 2.54, 208.28, 180, -1.8, 1.5); gnd(xx + 2.54, 208.28, 1.8, 1.5)
for i, (net, v) in enumerate((('+5VA', 5), ('-5VA', -5))):
    xx = 185.42 + 25.4 * i
    put('VOL_Sim:VSRC', f'V{i + 2}', xx, 200.66, f'{v} V', {'Sim.Device': 'V', 'Sim.Type': 'DC', 'Sim.Pins': '1=+ 2=-', 'Sim.Params': f'dc={v}'}, rp=(3.8, -1), vp=(3.8, 1.5))
    power(net, xx, 195.58, 0, -2.2, -4); flag(xx + 7.62, 195.58); wire((xx, 195.58), (xx + 7.62, 195.58)); gnd(xx, 205.74)
flag(236.22, 205.74); gnd(236.22, 205.74)
text('Change N0 to set the volume: 0 = 0 dB, 1 = -0.5 dB ... 119 = -59.5 dB, 120 = mute. It changes to N1 at time TSTEP, the coarse stage TDC later.', 30.48, 228.6)
for s, yy in (('.param N0=19 N1=20 TSTEP=2.25m TDC=0.2u', 236.22), ('.tran 0.2u 5m', 241.3)):
    text(s, 30.48, yy)
text('Models: volume_models.lib, our own, from data sheet figures. The op-amp models have no clipping, slewing or distortion.', 30.48, 248.92)
P = os.path.join(OUT, N + '.kicad_sch')
sh.write(P, ROOT)
s = open(P, encoding='utf8').read().replace('(paper "A3")', '(paper "A3")\n\t(title_block (title "Discrete volume control - one leg") (date "2026-12-24") (rev "SIM") (company "OHDSP"))', 1)
open(P, 'w', encoding='utf8', newline='\n').write(s)

pro = json.load(open(os.path.join(PGA, 'base.kicad_pro'), encoding='utf8'))
pro['meta']['filename'] = N + '.kicad_pro'
pro['libraries'] = {'pinned_footprint_libs': [], 'pinned_symbol_libs': []}
pro['schematic']['top_level_sheets'] = [{'filename': N + '.kicad_sch', 'name': N, 'uuid': ROOT}]
pro['sheets'] = [[ROOT, N]]
if not os.path.exists(os.path.join(OUT, N + '.kicad_pro')): w(N + '.kicad_pro', json.dumps(pro, indent=2) + '\n')
print('written')
