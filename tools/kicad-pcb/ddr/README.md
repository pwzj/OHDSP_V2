# DDR4 routing

Takes ST's MB1936 tracks between U27 and its first DRAM (same balls, same relative position as our U1 and U201), and re-spaces them for our stackup. Track directions are kept; vertices move to maximise spacing while each net keeps its length relative to its group.

Run in number order with a scratch folder as the first argument; `3_spread.py` runs as `F.Cu 13 .25 power`, `B.Cu 16 .25 signal`, `F.Cu 13 .25 fixed`. 0 and 6 need KiCad's Python, 3 to 5 need numpy, scipy and shapely.
`1` also needs `ev1.json` from `../ev1_seeds.py`. **`6_write.py` deletes all tracks and zones on the board it is given**, so do not run it on a board with other routing.
