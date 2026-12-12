# Handoff – <Board title>

This file lets a new session (or a person) continue this board without earlier chat history. Update it at the end of each working session. Last updated: <date>.

## 1. Where things are
| What | Where |
|---|---|
| Repository / branch | |
| Board folder | `OHDSPV10/<folder>/` |
| KiCad project | `KiCad-Project/<BOARD>.kicad_pro` |
| Design decisions | `Design-Notes.md` |
| Connector reference | `CONNECTORS.md` (hand-written), `CONNECTORS-netlist.md` (generated) |
| Generator and checks | `gen/`; [gen/README.md](gen/README.md) lists every script and whether it writes files |

**Git state:** last commit, what is pushed, which branches still need merging.

**Working rules:** for example, commit or push only when asked, and the commit message format.

## 2. Phase
- [ ] Generator phase: sheets are made by `gen/sheets/*.py`. Change the scripts, never the `.kicad_sch` files.
- [ ] Hand-edit phase: sheets are edited in KiCad. Generator scripts removed on <date>, or guarded.

## 3. Sheets
| Page | Sheet | Refs | Script | Status |
|---|---|---|---|---|

Last check: ERC <errors>/<warnings>; `verify.py` <result>.

## 4. Open items
1.

## 5. Next steps
1.
