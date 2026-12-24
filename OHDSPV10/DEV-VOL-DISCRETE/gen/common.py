"""Shared helpers for the sheet scripts: paths, libraries, stable UUIDs, and the overwrite guard.

Overwrite guard
---------------
Every file the generator writes is recorded in gen/generated.json with a hash of its content. Before a file
is written again, its current content is hashed and compared:

  * file missing                -> written
  * file unchanged since the generator wrote it -> written
  * file changed (hand edited in KiCad), or present but never generated -> REFUSED

Pass --force on the command line to overwrite anyway. Hashes ignore CR/LF differences, so a git checkout
on Windows does not trip the guard. Opening a sheet in KiCad and saving it counts as a hand edit.
"""
import os, sys, json, uuid, hashlib, datetime

GEN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GEN)
import board                                    # noqa: E402
from schgen import Lib                          # noqa: E402
from neat import NeatSheet                      # noqa: E402

BOARD_DIR = os.path.dirname(GEN)
PRJ = os.path.join(BOARD_DIR, 'KiCad-Project')
FORCE = '--force' in sys.argv
UUIDS = os.path.join(GEN, 'uuids.json')
RECORD = os.path.join(GEN, 'generated.json')
EXPECTED = os.path.join(GEN, 'expected')       # <sheet>.json intended connections for verify.py (keep in git: still useful after hand editing)


def _load(p):
    return json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}


def _save(p, d):
    with open(p, 'w', encoding='utf8', newline='\n') as fh:
        json.dump(d, fh, indent=1, sort_keys=True)
        fh.write('\n')


def stable_uuid(key):
    """UUID for `key` (e.g. 'root', 'sheet:Power_3V3'), created once and kept in gen/uuids.json.
    Keep uuids.json in git: KiCad links symbols on sub-sheets to the root through these UUIDs."""
    d = _load(UUIDS)
    if key not in d:
        d[key] = str(uuid.uuid4())
        _save(UUIDS, d)
    return d[key]


def _hash(path):
    return hashlib.sha256(open(path, 'rb').read().replace(b'\r\n', b'\n')).hexdigest()


def guard(path):
    """Raise SystemExit if `path` may hold hand edits. See the module docstring."""
    rel = os.path.relpath(path, BOARD_DIR).replace('\\', '/')
    if FORCE or not os.path.exists(path):
        return rel
    rec = _load(RECORD).get(rel)
    if rec != _hash(path):
        why = 'it was never written by the generator' if rec is None else 'it has changed since the generator wrote it'
        raise SystemExit(f'REFUSED: {rel} - {why} (hand edits?).\n'
                         f'  Nothing was written. Re-run with --force to overwrite it and lose those edits.')
    return rel


def record(path):
    rel = os.path.relpath(path, BOARD_DIR).replace('\\', '/')
    d = _load(RECORD)
    d[rel] = _hash(path)
    _save(RECORD, d)


def lib():
    """Lib object for every symbol library in board.SYM_LIBS (absolute paths)."""
    return Lib({k: os.path.normpath(os.path.join(PRJ, v[0])) for k, v in board.SYM_LIBS.items()})


def new_sheet(name, power_nets=('GND',), global_nets=()):
    """Start a sub-sheet listed in board.SHEETS. Returns a NeatSheet: describe parts with sh.part(...),
    notes with sh.text(...), ERC flags with sh.pwr_flag(net), then call finish(sh, name)."""
    if name not in [s for s, _ in board.SHEETS]:
        raise SystemExit(f'{name} is not in board.SHEETS (gen/board.py)')
    sh = NeatSheet(lib(), board.BOARD, f"/{stable_uuid('root')}/{stable_uuid('sheet:' + name)}", board.POWER_LIB)
    sh.power_nets = set(power_nets)
    sh.global_nets = set(global_nets)
    return sh


def new_drawing(name, power_nets=('GND',), global_nets=(), paper='A3'):
    """Like new_sheet, but the script places everything itself (see draw.py)."""
    from draw import Drawing
    if name not in [s for s, _ in board.SHEETS]:
        raise SystemExit(f'{name} is not in board.SHEETS (gen/board.py)')
    sh = Drawing(lib(), board.BOARD, f"/{stable_uuid('root')}/{stable_uuid('sheet:' + name)}", board.POWER_LIB, paper)
    sh.power_nets, sh.global_nets = set(power_nets), set(global_nets)
    return sh


def title_block(page_title):
    from sx import Q
    return ['title_block', ['title', Q(page_title)], ['date', Q(datetime.date.today().isoformat())],
            ['rev', Q(board.REV)], ['company', Q(board.COMPANY)]]


def finish(sh, name):
    """Lay out and write KiCad-Project/<name>.kicad_sch (guarded), plus gen/expected/<name>.json."""
    from sx import loads, dumps
    path = os.path.join(PRJ, name + '.kicad_sch')
    guard(path)
    sh.write(path, stable_uuid('file:' + name))
    # add a title block after the paper entry so the sheet carries board name / rev
    t = loads(open(path, encoding='utf8').read())[0]
    i = [n for n, c in enumerate(t) if isinstance(c, list) and c[0] == 'paper'][0]
    t.insert(i + 1, title_block(f'{board.TITLE} - {name}'))
    # every part keeps its UUID when a sheet is redrawn: KiCad links the PCB footprints to the symbols through it
    from sx import Q, kid, kids
    for it in kids(t, 'symbol'):
        ref = next(p[2] for p in kids(it, 'property') if p[1] == 'Reference')
        unit = kid(it, 'unit')[1]
        ref += '' if ref.startswith('#') or int(unit) == 1 else f'/{unit}'
        if not ref.startswith('#'):
            kid(it, 'uuid')[1] = Q(stable_uuid('symbol:' + ref))
    with open(path, 'w', encoding='utf8', newline='\n') as fh:
        fh.write(dumps(t) + '\n')
    record(path)
    os.makedirs(EXPECTED, exist_ok=True)
    _save(os.path.join(EXPECTED, name + '.json'), {f'{r}.{p}': n for (r, p), n in sh.expected.items()})
    print(f'{name}: written ({len(sh.expected)} pin connections, paper {sh.paper})')
