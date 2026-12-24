"""Add the KiCad 10 stock parts used by the Tile DSP board (DEV-DSP-ECP5-RevA) to kicad-libs-v10.

  python tools/kicad-gen/addstock_tiledsp.py [repo root]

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
    ('Package_BGA', 'Lattice_caBGA-381_17x17mm_Layout20x20_P0.8mm', ICS),
    ('Package_QFP', 'LQFP-48_7x7mm_P0.5mm', ICS),
    ('Package_SO', 'SOIC-8_5.3x5.3mm_P1.27mm', ICS),
    ('Package_SO', 'TSOP-II-54_22.2x10.16mm_P0.8mm', ICS),
    ('Package_TO_SOT_SMD', 'SOT-583-8', ICS),
    ('Package_TO_SOT_SMD', 'SOT-23', ICS),
    ('Package_SO', 'TSSOP-20_4.4x6.5mm_P0.65mm', ICS),
    ('Inductor_SMD', 'L_Wuerth_XHMI-6060', PAS),
    ('Inductor_SMD', 'L_Wuerth_MAPI-4030', PAS),
]
SYMBOLS = [                         # our library, stock library, symbol, footprint, MPN (, new name)
    ('OHDSP_IC_FPGA', 'FPGA_Lattice', 'LFE5U-85F-6BG381x', ICS + ':' + FOOTPRINTS[0][1], 'LFE5U-85F-6BG381C (Lattice)'),
    ('OHDSP_IC_MCUs', 'MCU_ST_STM32G0', 'STM32G0B1CETx', ICS + ':' + FOOTPRINTS[1][1], 'STM32G0B1CET6 (ST)'),
    ('OHDSP_IC_Memory', 'Memory_Flash', 'W25Q128JVS', ICS + ':' + FOOTPRINTS[2][1], 'W25Q128JVSIQ (Winbond)'),
    ('OHDSP_IC_Memory', 'Memory_RAM', 'MT48LC16M16A2TG', ICS + ':' + FOOTPRINTS[3][1], 'AS4C16M16SA-6TCN (Alliance)'),
    ('OHDSP_IC_Power', 'Regulator_Switching', 'TPS62933', ICS + ':SOT-583-8', 'TPS62933DRLR (TI)'),
    ('OHDSP_IC_Power', 'Regulator_Linear', 'TLV75725PDBV', ICS + ':SOT-23-5', 'TLV75725PDBVR (TI)'),
    ('OHDSP_IC_Power', 'Regulator_Linear', 'LP5907MFX-3.3', ICS + ':SOT-23-5', 'LP5907MFX-3.3/NOPB (TI)'),
    ('OHDSP_IC_Power', 'Power_Supervisor', 'TPS3839DBZ', ICS + ':SOT-23', 'TPS3839K33DBZR (TI)'),
    # the 74HC244 drawing; pin numbers checked against TI's SN74LVC244A data sheet, table 4-1
    ('OHDSP_IC_Interface', '74xx', '74HC244', ICS + ':TSSOP-20_4.4x6.5mm_P0.65mm', 'SN74LVC244APWR (TI)', 'SN74LVC244A'),
    ('OHDSP_Discretes', 'Device', 'FerriteBead', PAS + ':L_0603_1608Metric', ''),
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
            if p[1] in ('Value', 'Datasheet'):
                p[2] = Q(new if p[1] == 'Value' else 'https://www.ti.com/lit/ds/symlink/sn74lvc244a.pdf')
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
