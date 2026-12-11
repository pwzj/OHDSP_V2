"""Copy KiCad 10 stock symbols/footprints used by the Streamer into kicad-libs-v10, flattening 'extends' and
repointing footprints at the OHDSP libraries.  Also builds the generated eMMC and PCIe clock symbols.
usage: stocklibs.py <kicad-libs-v10>"""
import os, sys, shutil, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sx import *
from symgen import ic

L = sys.argv[1].rstrip('/') + '/'
K = 'C:/Program Files/KiCad/10.0/share/kicad/'
PI, PO, I, O, B, OC, P, NC = 'power_in', 'power_out', 'input', 'output', 'bidirectional', 'open_collector', 'passive', 'no_connect'

def header():
    return ['kicad_symbol_lib', ['version', '20251024'], ['generator', Q('kicad_symbol_editor')], ['generator_version', Q('10.0')]]

_cache = {}
def stock(lib, name):
    if lib not in _cache:
        _cache[lib] = {s[1]: s for s in kids(loads(open(K + 'symbols/' + lib + '.kicad_sym', encoding='utf8').read())[0], 'symbol')}
    return _cache[lib][name]

def flat(lib, name, new=None, footprint=None, value=None, extra=None):
    """Return a self-contained copy of a stock symbol (base graphics + derived properties)."""
    d = copy.deepcopy(stock(lib, name))
    ext = kid(d, 'extends')
    if ext:
        base = copy.deepcopy(stock(lib, ext[1]))
        props = {p[1]: p for p in kids(d, 'property')}
        out = [x for x in base if not (isinstance(x, list) and x[0] == 'property')]
        bprops = [p for p in kids(base, 'property')]
        merged = [props.pop(p[1], p) for p in bprops] + list(props.values())
        out = out[:2] + merged + out[2:]
        for sub in kids(out, 'symbol'):
            sub[1] = Q(str(sub[1]).replace(str(ext[1]), str(name), 1))
        d = out
    new = new or name
    for sub in kids(d, 'symbol'):
        sub[1] = Q(str(sub[1]).replace(str(name), new, 1))
    d[1] = Q(new)
    for p in kids(d, 'property'):
        if p[1] == 'Footprint' and footprint is not None: p[2] = Q(footprint)
        if p[1] == 'Value': p[2] = Q(value or new)
    for k, v in (extra or {}).items():
        d.insert(3, ['property', Q(k), Q(v), ['at', '0', '0', '0'], ['hide', 'yes'], ['effects', ['font', ['size', '1.27', '1.27']]]])
    return d

def copy_fp(src, dst_lib):
    os.makedirs(L + 'Footprints/' + dst_lib + '.pretty', exist_ok=True)
    shutil.copy(K + 'footprints/' + src, L + 'Footprints/' + dst_lib + '.pretty/')

# ---- footprints
copy_fp('Package_TO_SOT_SMD.pretty/SOT-23-3.kicad_mod', 'OHDSP-ICs-Semis')
copy_fp('Package_SON.pretty/USON-10_2.5x1.0mm_P0.5mm.kicad_mod', 'OHDSP-ICs-Semis')
copy_fp('Package_BGA.pretty/LFBGA-153_11.5x13mm_Layout14x14_P0.5mm.kicad_mod', 'OHDSP-ICs-Semis')
copy_fp('Connector_PinHeader_1.27mm.pretty/PinHeader_2x05_P1.27mm_Vertical_SMD.kicad_mod', 'OHDSP-Electromech')
copy_fp('Button_Switch_THT.pretty/SW_DIP_SPSTx04_Slide_9.78x12.34mm_W7.62mm_P2.54mm.kicad_mod', 'OHDSP-Electromech')
copy_fp('Connector_Card.pretty/microSD_HC_Hirose_DM3AT-SF-PEJM5.kicad_mod', 'OHDSP-Electromech')

# ---- OHDSP_Discretes
disc = header() + [
    flat('Diode', 'BAT54C', footprint='OHDSP-ICs-Semis:SOT-23-3', value='BAT54CFILM'),
    flat('Switch', 'SW_DIP_x04', footprint='OHDSP-Electromech:SW_DIP_SPSTx04_Slide_9.78x12.34mm_W7.62mm_P2.54mm'),
    flat('Power_Protection', 'TPD4E05U06DQA', footprint='OHDSP-ICs-Semis:USON-10_2.5x1.0mm_P0.5mm'),
]
os.makedirs(L + 'OHDSP_Discretes', exist_ok=True)
open(L + 'OHDSP_Discretes/OHDSP_Discretes.kicad_sym', 'w', encoding='utf8').write(dumps(disc) + '\n')

# ---- OHDSP_Connectors
conn = header() + [
    flat('Connector', 'Micro_SD_Card_Det_Hirose_DM3AT', footprint='OHDSP-Electromech:microSD_HC_Hirose_DM3AT-SF-PEJM5',
         value='DM3AT-SF-PEJM5', extra={'MPN': 'DM3AT-SF-PEJM5 (Hirose)'}),
    flat('Connector', 'Bus_M.2_Socket_E', footprint='', value='M.2 Key E',
         extra={'MPN': 'TBD: M.2 Key E socket, e.g. TE 2199230-4 / Amphenol MDT420E01001 (vendor footprint needed)'}),
]
os.makedirs(L + 'OHDSP_Connectors', exist_ok=True)
open(L + 'OHDSP_Connectors/OHDSP_Connectors.kicad_sym', 'w', encoding='utf8').write(dumps(conn) + '\n')

# ---- eMMC (JEDEC JESD84 153-ball): append/replace in OHDSP_IC_Memory
EMMC = {'A3': 'DAT0', 'A4': 'DAT1', 'A5': 'DAT2', 'B2': 'DAT3', 'B3': 'DAT4', 'B4': 'DAT5', 'B5': 'DAT6', 'B6': 'DAT7',
        'M5': 'CMD', 'M6': 'CLK', 'K5': 'RST_n', 'H5': 'DS', 'C2': 'VDDi',
        'E6': 'VCC', 'F5': 'VCC', 'J10': 'VCC', 'K9': 'VCC', 'C6': 'VCCQ', 'M4': 'VCCQ', 'N4': 'VCCQ', 'P3': 'VCCQ', 'P5': 'VCCQ',
        'E7': 'VSS', 'G5': 'VSS', 'H10': 'VSS', 'K8': 'VSS', 'C4': 'VSSQ', 'N2': 'VSSQ', 'N5': 'VSSQ', 'P4': 'VSSQ', 'P6': 'VSSQ'}
by = {}
for k, v in EMMC.items(): by.setdefault(v, []).append(k)
left = [(by['CLK'][0], 'CLK', I), (by['CMD'][0], 'CMD', B), None, (by['RST_n'][0], 'RST_n', I), (by['DS'][0], 'DS', O),
        None, (by['VDDi'][0], 'VDDi', P)]
right = [(by[f'DAT{i}'][0], f'DAT{i}', B) for i in range(8)]
top = [(b, 'VCC', PI) for b in by['VCC']] + [(b, 'VCCQ', PI) for b in by['VCCQ']]
bot = [(b, 'VSS', PI) for b in by['VSS']] + [(b, 'VSSQ', PI) for b in by['VSSQ']]
emmc = ic('eMMC_JEDEC_153', left, right, bot, top, footprint='OHDSP-ICs-Semis:LFBGA-153_11.5x13mm_Layout14x14_P0.5mm',
          description='eMMC 5.1, JEDEC 153-ball 11.5x13 mm 0.5 mm pitch (functional balls only; NC/RFU balls left open). '
                      'Check the ball map against the chosen part.',
          keywords='eMMC MMC flash', fp_filters='*BGA*153*',
          extra={'MPN': 'MTFC8GAKAJCN-4M IT (Micron 8 GB) or EMMC08G-MV28 (Kingston)'})
mp = L + 'OHDSP_IC_Memory/OHDSP_IC_Memory.kicad_sym'
t = loads(open(mp, encoding='utf8').read())[0]
t[:] = [x for x in t if not (isinstance(x, list) and x[0] == 'symbol' and x[1] == 'eMMC_JEDEC_153')] + [emmc]
open(mp, 'w', encoding='utf8').write(dumps(t) + '\n')

# ---- PCIe 100 MHz clock generator (EV1 U33)
dsc = ic('DSC557-0344FI0', [('1', 'OE', I), ('12', 'VDD', PI), ('13', 'VDD', PI)],
         [('11', 'OUT0+', O), ('10', 'OUT0-', O), None, ('8', 'OUT1+', O), ('9', 'OUT1-', O)],
         [(str(n), 'GND', PI) for n in (2, 3, 4, 5, 6, 7, 14, 15)],
         footprint='OHDSP-ICs-Semis:Microchip_DSC557_QFN-14_3.2x2.5mm',
         description='Crystal-less 2-output 100 MHz HCSL PCIe clock generator (pins 2-7 tied to GND as on ST MB1936).',
         keywords='PCIe clock HCSL 100MHz', extra={'MPN': 'DSC557-0344FI0-T (Microchip)'})
os.makedirs(L + 'OHDSP_IC_Clock', exist_ok=True)
open(L + 'OHDSP_IC_Clock/OHDSP_IC_Clock.kicad_sym', 'w', encoding='utf8').write(dumps(header() + [dsc]) + '\n')
print('stock libs ok')
