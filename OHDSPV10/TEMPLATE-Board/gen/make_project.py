"""Create the KiCad project files and (re)write the root sheet from gen/board.py.

  python gen/make_project.py [--force]

* KiCad-Project/<BOARD>.kicad_pro, sym-lib-table, fp-lib-table: created only if missing, never overwritten
  (KiCad itself rewrites the .kicad_pro; edit the lib tables in KiCad or delete them to regenerate).
* KiCad-Project/<BOARD>.kicad_sch (root): one sheet symbol per board.SHEETS entry on an A3 grid, in page
  order. GUARDED: refused if the root was edited by hand since it was generated (see common.py); --force
  overwrites. Sheet symbols carry no sheet pins: the sub-sheets connect through global labels.
"""
import os, json
from common import board, PRJ, guard, record, stable_uuid, title_block, GEN
from sx import Q, dumps

os.makedirs(PRJ, exist_ok=True)
B = board.BOARD


def create_once(name, text):
    p = os.path.join(PRJ, name)
    if os.path.exists(p):
        print(f'{name}: exists, left alone')
        return
    with open(p, 'w', encoding='utf8', newline='\n') as fh:
        fh.write(text)
    print(f'{name}: created')


def lib_table(kind, libs):
    rows = [f'\t(lib (name "{k}") (type "KiCad") (uri "${{KIPRJMOD}}/{v[0]}") (options "") (descr "{v[1]}"))'
            for k, v in libs.items()]
    return f'({kind}\n\t(version 7)\n' + '\n'.join(rows) + '\n)\n'


root_uuid = stable_uuid('root')

# ---- project file: KiCad 10 settings (ERC severities, net classes, text sizes) copied from base.kicad_pro
pro = json.load(open(os.path.join(GEN, 'base.kicad_pro'), encoding='utf8'))
pro['meta']['filename'] = B + '.kicad_pro'
pro['libraries'] = {'pinned_footprint_libs': [], 'pinned_symbol_libs': []}
sch = pro['schematic']
sch['top_level_sheets'] = [{'filename': B + '.kicad_sch', 'name': B, 'uuid': root_uuid}]
sch['used_designators'] = ''
pro['sheets'] = [[root_uuid, B]] + [[stable_uuid('sheet:' + n), n] for n, _ in board.SHEETS]
create_once(B + '.kicad_pro', json.dumps(pro, indent=2) + '\n')
create_once('sym-lib-table', lib_table('sym_lib_table', board.SYM_LIBS))
create_once('fp-lib-table', lib_table('fp_lib_table', board.FP_LIBS))


# ---- root sheet
def font(size=1.27):
    return ['effects', ['font', ['size', str(size), str(size)]]]


def sheet_symbol(name, page, x, y, w=41.91, h=40.64):
    return ['sheet', ['at', str(x), str(y)], ['size', str(w), str(h)],
            ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'],
            ['fields_autoplaced', 'yes'], ['stroke', ['width', '0.1524'], ['type', 'solid']],
            ['fill', ['color', '0', '0', '0', '0']], ['uuid', Q(stable_uuid('sheet:' + name))],
            ['property', Q('Sheetname'), Q(name), ['at', str(x), str(round(y - 0.71, 2)), '0'],
             ['show_name', 'no'], ['do_not_autoplace', 'no'], font() + [['justify', 'left', 'bottom']]],
            ['property', Q('Sheetfile'), Q(name + '.kicad_sch'), ['at', str(x), str(round(y + h + 0.58, 2)), '0'],
             ['show_name', 'no'], ['do_not_autoplace', 'no'], font() + [['justify', 'left', 'top']]],
            ['instances', ['project', Q(B), ['path', Q('/' + root_uuid), ['page', Q(str(page))]]]]]


items = []
for i, (name, _) in enumerate(board.SHEETS):
    items.append(sheet_symbol(name, i + 2, 30.48 + (i % 4) * 88.9, 45.72 + (i // 4) * 58.42))
items.append(['text', Q(board.TITLE), ['exclude_from_sim', 'no'], ['at', '15', '18', '0'],
              ['effects', ['font', ['size', '3', '3'], ['thickness', '0.3'], ['bold', 'yes']], ['justify', 'left']],
              ['uuid', Q(stable_uuid('root:title'))]])
doc = ['kicad_sch', ['version', '20260306'], ['generator', Q('eeschema')], ['generator_version', Q('10.0')],
       ['uuid', Q(root_uuid)], ['paper', Q('A3')], title_block(board.TITLE), ['lib_symbols']] + items + \
      [['sheet_instances', ['path', Q('/'), ['page', Q('1')]]], ['embedded_fonts', 'no']]

rp = os.path.join(PRJ, B + '.kicad_sch')
guard(rp)
with open(rp, 'w', encoding='utf8', newline='\n') as fh:
    fh.write(dumps(doc) + '\n')
record(rp)
print(f'{B}.kicad_sch: root written with {len(board.SHEETS)} sheet symbols')
