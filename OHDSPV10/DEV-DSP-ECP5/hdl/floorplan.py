# Floorplan for up to 18 tiles on the LFE5U-85F, or 12 on the 45F. Use with: nextpnr-ecp5 --pre-place floorplan.py
#
# Each tile gets its own area, with enough multipliers (it needs 4) and exactly the 8 block RAMs it needs.
# A strip in the middle holds the host link, meters and frame bus.
import re

if max(ctx.getBelLocation(b).x for b in ctx.getBels()) > 100:
    # 85F: multipliers in rows 10, 34, 58; block RAM in rows 22, 46, 70, 82. Row 82 is left free for FIR and delay
    COLUMNS = [(2, 21), (22, 39), (40, 57), (67, 86), (87, 104), (105, 124)]
    ROWS = [(2, 27), (28, 53), (54, 79)]
    CENTRE = (58, 2, 66, 53)
    # (column, row) for each tile. Tiles 4n to 4n+3 share a bus selector, so each group of four is kept together
    PLACES = [(0, 0), (1, 0), (0, 1), (1, 1),
              (2, 0), (3, 0), (2, 1), (3, 1),
              (4, 0), (5, 0), (4, 1), (5, 1),
              (2, 2), (3, 2), (1, 2), (4, 2),
              (0, 2), (5, 2)]
else:
    # 45F: multipliers in rows 22, 46; block RAM in rows 10, 34, 58. The top two rows of tiles share multiplier row 22,
    # which has 8 for each column of tiles
    COLUMNS = [(2, 21), (22, 39), (51, 68), (69, 88)]
    ROWS = [(2, 23), (22, 45), (46, 69)]
    CENTRE = (40, 2, 50, 69)
    PLACES = [(0, 0), (1, 0), (0, 1), (1, 1),
              (2, 0), (3, 0), (2, 1), (3, 1),
              (0, 2), (1, 2), (2, 2), (3, 2)]

pattern = re.compile(r"\bg\[(\d+)\]\.u\.i\.")
found = {}
for name, cell in ctx.cells:
    m = pattern.search(name)
    if m:
        found.setdefault(int(m.group(1)), []).append(name)
if found and max(found) >= len(PLACES):
    raise Exception("this floorplan has room for %d tiles only" % len(PLACES))
for t in sorted(found):
    column, row = PLACES[t]
    ctx.createRectangularRegion("tile%d" % t, COLUMNS[column][0], ROWS[row][0], COLUMNS[column][1], ROWS[row][1])
    for name in found[t]:
        ctx.constrainCellToRegion(name, "tile%d" % t)
ctx.createRectangularRegion("centre", *CENTRE)
# Host link, meters, and the shared part of the core apart from the audio port registers, which belong near the pins
wanted = re.compile(r"(^|\.)(ctl|mtr)\.|(^|\.)core\.(?!g\[|ain|aq|ohold|oe|od|ext_)")
centre = [name for name, cell in ctx.cells if wanted.search(name) and not pattern.search(name)]
for name in centre:
    ctx.constrainCellToRegion(name, "centre")
print("floorplan: %d host link, meter and bus cells in the centre" % len(centre))
print("floorplan: %d tiles, %d cells constrained" % (len(found), sum(map(len, found.values()))))
