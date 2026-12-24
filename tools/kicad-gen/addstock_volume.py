"""Add the KiCad 10 stock parts used by the volume control board (DEV-VOL-PGA4311) to kicad-libs-v10.

  python tools/kicad-gen/addstock_volume.py [repo root]

Each symbol is copied out of the stock library, made self-contained ('extends' flattened) and pointed at a footprint
in the OHDSP libraries. Only missing symbols and footprints are added: existing ones are left alone, so it is safe to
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
]
SYMBOLS = [                         # our library, stock library, symbol, footprint, MPN (, new name)
    ('OHDSP_IC_Audio', 'Audio', 'PGA4311', ICS + ':' + FOOTPRINTS[0][1], 'PGA4311UA (TI)'),
    ('OHDSP_IC_Power', 'Regulator_Linear', 'LM337_SOT223', 'OHDSP-V1-Footprints:IC-SOT-223', 'LM337IMP/NOPB (TI)'),
    ('OHDSP_IC_Memory', 'Memory_NVRAM', 'FM24CL16B', ICS + ':' + FOOTPRINTS[1][1], 'FM24CL16B-G (Infineon)'),
    ('OHDSP_Discretes', 'Relay', 'Omron_G6K-2', 'OHDSP-Electromech:' + FOOTPRINTS[2][1], 'G6K-2F-Y-TR DC5 (Omron)'),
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


for lib, fp, dst in FOOTPRINTS:
    out = os.path.join(L, 'Footprints', dst + '.pretty', fp + '.kicad_mod')
    if os.path.exists(out):
        print('kept ', fp); continue
    shutil.copy(f'{K}footprints/{lib}.pretty/{fp}.kicad_mod', out)
    print('added', fp)
for dst, lib, name, fp, mpn, *new in SYMBOLS:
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
    new = '\t' + dumps(flat(lib, src, fp, mpn, *new), 1).replace('\n', nl)      # appended as text: other symbols untouched
    open(path, 'w', encoding='utf8', newline='').write(body[:-1].rstrip() + nl + new + nl + ')' + nl)
    print('added', name, '->', dst)
