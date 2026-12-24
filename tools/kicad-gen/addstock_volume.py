"""Add the KiCad 10 stock parts used by the volume control boards (DEV-VOL-PGA4311, DEV-VOL-DISCRETE) to kicad-libs-v10.

  python tools/kicad-gen/addstock_volume.py [repo root]

Each symbol is copied out of the stock library, made self-contained ('extends' flattened) and pointed at a footprint
in the OHDSP libraries. The ADG1434 is not in KiCad and is drawn here (pins: Analog Devices data sheet rev C). Only missing symbols and footprints are added: existing ones are left alone, so it is safe to
run again. Run it after stocklibs.py, which rewrites OHDSP_Discretes from scratch.
"""
import copy, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sx import *

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
L = os.path.join(ROOT, 'kicad-libs-v10')
K = 'C:/Program Files/KiCad/10.0/share/kicad/'
ICS, PAS = 'OHDSP-ICs-Semis', 'OHDSP-Passives'

FOOTPRINTS = [                      # stock library / footprint -> our library
    ('Package_SO', 'SOIC-28W_7.5x17.9mm_P1.27mm', ICS),
    ('Package_SO', 'SOIC-8_3.9x4.9mm_P1.27mm', ICS),
    ('Relay_SMD', 'Relay_DPDT_Omron_G6K-2F-Y', 'OHDSP-Electromech'),
    ('Capacitor_THT', 'C_Rect_L7.2mm_W7.2mm_P5.00mm_FKS2_FKP2_MKS2_MKP2', PAS),
    ('Package_SO', 'TSSOP-16_4.4x5mm_P0.65mm', ICS),
    ('Package_SO', 'TSSOP-20_4.4x6.5mm_P0.65mm', ICS),
]
SYMBOLS = [                         # our library, stock library, symbol, footprint, MPN (, new name)
    ('OHDSP_IC_Audio', 'Audio', 'PGA4311', ICS + ':' + FOOTPRINTS[0][1], 'PGA4311UA (TI)'),
    ('OHDSP_IC_Power', 'Regulator_Linear', 'LM337_SOT223', 'OHDSP-V1-Footprints:IC-SOT-223', 'LM337IMP/NOPB (TI)'),
    ('OHDSP_IC_Memory', 'Memory_NVRAM', 'FM24CL16B', ICS + ':' + FOOTPRINTS[1][1], 'FM24CL16B-G (Infineon)'),
    ('OHDSP_Discretes', 'Relay', 'Omron_G6K-2', 'OHDSP-Electromech:' + FOOTPRINTS[2][1], 'G6K-2F-Y-TR DC5 (Omron)'),
    ('OHDSP_IC_Audio', 'Amplifier_Operational', 'OPA1612AxD', ICS + ':' + FOOTPRINTS[1][1], 'OPA1612AIDR (TI)', 'OPA1612'),
    ('OHDSP_IC_Audio', 'Amplifier_Operational', 'OPA1656ID', ICS + ':' + FOOTPRINTS[1][1], 'OPA1656IDR (TI)', 'OPA1656'),
    ('OHDSP_IC_Interface', '74xx', '74HCT595', ICS + ':' + FOOTPRINTS[4][1], '74HCT595PW (Nexperia)'),
]
HEAD = '(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "kicad_symbol_editor")\n\t(generator_version "10.0")\n)\n'
cache = {}


def stock(lib, name):
    if lib not in cache:
        t = loads(open(f'{K}symbols/{lib}.kicad_sym', encoding='utf8').read())[0]
        cache[lib] = {s[1]: s for s in kids(t, 'symbol')}
    return cache[lib][name]


def flat(lib, name, footprint, mpn, new=None):
    d = copy.deepcopy(stock(lib, name))
    ext = kid(d, 'extends')
    if ext:
        base = copy.deepcopy(stock(lib, ext[1]))
        props = {p[1]: p for p in kids(d, 'property')}
        merged = [props.pop(p[1], p) for p in kids(base, 'property')] + list(props.values())
        rest = [x for x in base if not (isinstance(x, list) and x[0] == 'property')]
        for sub in kids(rest, 'symbol'):
            sub[1] = Q(str(sub[1]).replace(str(ext[1]), name, 1))
        d = rest[:2] + merged + rest[2:]
        d[1] = Q(name)
    for p in kids(d, 'property'):
        if p[1] == 'Footprint':
            p[2] = Q(footprint)
    if new:
        for sub in kids(d, 'symbol'):
            sub[1] = Q(str(sub[1]).replace(name, new, 1))
        d[1] = Q(new)
        for p in kids(d, 'property'):
            if p[1] == 'Value':
                p[2] = Q(new)
    if mpn:
        d.insert(3, ['property', Q('MPN'), Q(mpn), ['at', '0', '0', '0'], ['hide', 'yes'],
                     ['effects', ['font', ['size', '1.27', '1.27']]]])
    return d



def adg1434():
    """Four changeover switches (units 1-4) drawn upright, common at the top, plus a supply unit. Drawn with IN low: D on B.
    VSS is named V- because KiCad's ERC takes a pin called VSS for ground."""
    pin = lambda t, x, y, r, name, n: (f'(pin {t} line (at {x} {y} {r}) (length 2.54) (name "{name}" (effects (font (size 1.016 1.016)))) '
                                       f'(number "{n}" (effects (font (size 1.016 1.016)))))')
    line = lambda *p: '(polyline (pts ' + ' '.join(f'(xy {x} {y})' for x, y in p) + ') (stroke (width 0.254) (type default)) (fill (type none)))'
    box = lambda w, h: f'(rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background)))'
    txt = lambda s, x, y: f'(text "{s}" (at {x} {y} 0) (effects (font (size 1.016 1.016))))'
    u = ''
    for k, (i, a, d, b) in enumerate(((1, 2, 3, 4), (10, 9, 8, 7), (11, 12, 13, 14), (20, 19, 18, 17)), 1):
        u += (f'(symbol "ADG1434_{k}_1" {box(3.81, 2.54)} {line((0, 2.54), (0, 1.524), (2.032, -1.27))} {line((-2.54, -2.54), (-2.54, -1.27))} '
              f'{line((2.54, -2.54), (2.54, -1.27))} {txt("A", -1.524, -1.778)} {txt("B", 1.524, -1.778)}'
              + pin('input', -6.35, 0, 0, f'IN{k}', i) + pin('passive', 0, 5.08, 270, f'D{k}', d)
              + pin('passive', -2.54, -5.08, 90, f'S{k}A', a) + pin('passive', 2.54, -5.08, 90, f'S{k}B', b) + ')')
    u += (f'(symbol "ADG1434_5_1" {box(5.08, 5.08)} {txt("VDD", 0, 3.81)} {txt("VSS", -2.54, -3.81)} {txt("GND", 2.54, -3.81)}'
          + pin('power_in', 0, 7.62, 270, 'VDD', 16) + pin('power_in', -2.54, -7.62, 90, 'V-', 5) + pin('power_in', 2.54, -7.62, 90, 'GND', 6)
          + pin('no_connect', 5.08, 0, 180, 'NC', 15).replace('(length 2.54)', '(length 0) (hide yes)') + ')')
    prop = ''.join(f'(property "{k}" "{v}" (at 0 0 0) {h} (effects (font (size 1.27 1.27))))' for k, v, h in (
        ('Reference', 'U', ''), ('Value', 'ADG1434', ''), ('MPN', 'ADG1434YRUZ (Analog Devices)', '(hide yes)'), ('Footprint', ICS + ':' + FOOTPRINTS[5][1], '(hide yes)'),
        ('Datasheet', 'https://www.analog.com/media/en/technical-documentation/data-sheets/ADG1433_1434.pdf', '(hide yes)'),
        ('Description', 'Quad SPDT switch, 4 ohm at +/-15 V, 7 ohm at +/-5 V, TSSOP-20', '(hide yes)')))
    return loads(f'(symbol "ADG1434" (pin_names (offset 0.508) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes) {prop} {u} (embedded_fonts no))')[0]


for lib, fp, dst in FOOTPRINTS:
    out = os.path.join(L, 'Footprints', dst + '.pretty', fp + '.kicad_mod')
    if os.path.exists(out):
        print('kept ', fp); continue
    shutil.copy(f'{K}footprints/{lib}.pretty/{fp}.kicad_mod', out)
    print('added', fp)
for dst, lib, name, fp, mpn, *new in SYMBOLS + [('OHDSP_IC_Audio', None, 'ADG1434', None, None)]:
    src, name = name, (new or [name])[0]
    path = os.path.join(L, dst, dst + '.kicad_sym')
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', encoding='utf8', newline='\n').write(HEAD)
    text = open(path, encoding='utf8', newline='').read()
    if f'(symbol "{name}"' in text:
        print('kept ', name); continue
    nl = '\r\n' if '\r\n' in text else '\n'
    body = text.rstrip()
    assert body.endswith(')')
    new = '\t' + dumps(flat(lib, src, fp, mpn, *new) if lib else adg1434(), 1).replace('\n', nl)      # appended as text: other symbols untouched
    open(path, 'w', encoding='utf8', newline='').write(body[:-1].rstrip() + nl + new + nl + ')' + nl)
    print('added', name, '->', dst)
