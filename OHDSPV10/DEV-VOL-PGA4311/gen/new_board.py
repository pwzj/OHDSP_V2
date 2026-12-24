"""Start a new board from this template.

  python OHDSPV10/TEMPLATE-Board/gen/new_board.py <FolderName> <ProjectName> ["Board title"]
  e.g. python OHDSPV10/TEMPLATE-Board/gen/new_board.py DEV-DAC-AK4499 DAC-AK4499 "OHDSP V10 DAC AK4499"

Creates OHDSPV10/<FolderName>/ next to this template (refuses if it exists) with:
  gen/          scripts copied from the template, board.py set to the new names,
                fresh uuids.json / generated.json (new UUIDs, nothing generated yet)
  docs          README.md, Design-Notes.md, HANDOFF.md, CONNECTORS.md copied as templates
Example sheet scripts are copied too; edit or delete them and their board.SHEETS entries, then run
  python OHDSPV10/<FolderName>/gen/generate.py
Nothing in the template folder is changed.
"""
import os, re, sys, shutil

if len(sys.argv) < 3:
    sys.exit(__doc__)
folder, project = sys.argv[1], sys.argv[2]
title = sys.argv[3] if len(sys.argv) > 3 else f'OHDSP V10 {project}'
GEN = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.dirname(GEN)
dst = os.path.join(os.path.dirname(TPL), folder)
if os.path.exists(dst):
    sys.exit(f'{dst} already exists: nothing done')

skip = shutil.ignore_patterns('uuids.json', 'generated.json', 'expected', 'out', '__pycache__')
shutil.copytree(GEN, os.path.join(dst, 'gen'), ignore=skip)
for doc in ('README.md', 'Design-Notes.md', 'HANDOFF.md', 'CONNECTORS.md'):
    if os.path.exists(os.path.join(TPL, doc)):
        shutil.copy(os.path.join(TPL, doc), dst)
bp = os.path.join(dst, 'gen', 'board.py')
s = open(bp, encoding='utf8').read()
s = re.sub(r"^BOARD = '.*'$", f"BOARD = '{project}'", s, flags=re.M)
s = re.sub(r"^TITLE = '.*'$", f"TITLE = {title!r}", s, flags=re.M)
open(bp, 'w', encoding='utf8', newline='\n').write(s)
os.makedirs(os.path.join(dst, 'KiCad-Project'))
print(f'created {dst}\nnext: edit gen/board.py and gen/sheets/*, then python {os.path.join(dst, "gen", "generate.py")}')
