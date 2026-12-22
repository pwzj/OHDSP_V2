"""Build the two footprints the Streamer schematic still lacks (writes library files).

  python tools/kicad-pcb/mkfootprints.py <repo root>

M2_KeyE_Socket_2230       from KiCad's CM5 demo "M.2 M Key socket 2230": same M.2 land pattern,
                          pins 59-66 put back and the Key E pins 24-31 left out.
CONN_DIL_2X8_BOX_1MM      V1 2x7 boxed header stretched by one 2.54 mm position.
"""
import re, sys, os, uuid
root = sys.argv[1]
SRC = r'C:\Program Files\KiCad\10.0\share\kicad\demos\cm5_minima\CM5IO.pretty\M.2 M Key socket 2230.kicad_mod'
FP = os.path.join(root, 'kicad-libs-v10', 'Footprints')

t = open(SRC, encoding='utf8').read()
t = t.replace('(footprint "M.2 M Key socket 2230"', '(footprint "M2_KeyE_Socket_2230"').replace('"M.2 M Key socket 2230"', '"M2_KeyE_Socket_2230"')
t = re.sub(r'\n\t\(property "Footprint".*?\n\t\)', '', t, flags=re.S)
t = re.sub(r'\n\t\(model .*?\n\t\)', '', t, flags=re.S)
# key-notch silk marks: Key M gap -> Key E gap
for a, b in (('5.2135', '-3.2865'), ('6.7765', '-1.7235'), ('5.4635', '-3.5365'), ('7.0265', '-1.9735')):
    t = t.replace(f' {a} ', f' {b} ')
t = t.replace('(solder_mask_margin 0.102)', '(solder_mask_margin 0.05)')   # leave a mask web between 0.5 mm pitch pads
t = t.replace('M.2 M Key', 'M.2 E Key')
pads = dict((int(m[1]), m[0]) for m in re.finditer(r'\n\t\(pad "(\d+)" smd.*?\n\t\)', t, re.S))
proto = pads[1]
for m in pads.values():
    t = t.replace(m, '')
out = ''
for n in range(1, 76):
    if 24 <= n <= 31:
        continue
    x = -9.25 + (n - 1) / 2 * 0.5 if n % 2 else -9.0 + (n - 2) / 2 * 0.5
    y = -5.275 if n % 2 else 2.275
    p = proto.replace('(pad "1"', f'(pad "{n}"')
    p = re.sub(r'\(at [^)]*\)', f'(at {x:g} {y:g})', p, count=1)
    p = re.sub(r'\(uuid "[^"]*"\)', f'(uuid "{uuid.uuid5(uuid.NAMESPACE_OID, "m2e%d" % n)}")', p)
    out += p
i = t.rstrip().rfind(')')
open(os.path.join(FP, 'OHDSP-Electromech.pretty', 'M2_KeyE_Socket_2230.kicad_mod'), 'w', encoding='utf8', newline='\n').write(t[:i].rstrip() + out + '\n)\n')

d = os.path.join(FP, 'OHDSP-V1-Footprints.pretty')
b = open(os.path.join(d, 'CONN_DIL_2X7_BOX_1MM.kicad_mod'), encoding='utf8').read().replace('2X7', '2X8')
# everything below the middle notch moves down 1.27, everything above moves up 1.27
def mv(m):
    y = float(m[3])
    y += 0 if abs(y) < 2.6 and m[1] != 'at' else (1.27 if y > 0 else -1.27)
    return f'({m[1]} {m[2]} {y:g}'
ps = re.findall(r'\n\t\(pad .*?\n\t\)', b, re.S)
body = b
for p in ps:
    body = body.replace(p, '')
body = re.sub(r'\((start|end|mid|center) (-?[\d.]+) (-?[\d.]+)', mv, body)
out = ''
for n in range(1, 17):
    p = re.sub(r'\(pad "\d+"', f'(pad "{n}"', ps[0 if n == 1 else 1], count=1)
    p = re.sub(r'\(at [^)]*\)', f'(at {-1.27 if n % 2 else 1.27} {-8.89 + (n - 1) // 2 * 2.54:g})', p, count=1)
    p = re.sub(r'\(uuid "[^"]*"\)', f'(uuid "{uuid.uuid5(uuid.NAMESPACE_OID, "box%d" % n)}")', p)
    out += p
i = body.rstrip().rfind(')')
open(os.path.join(d, 'CONN_DIL_2X8_BOX_1MM.kicad_mod'), 'w', encoding='utf8', newline='\n').write(body[:i].rstrip() + out + '\n)\n')
