# 10 x 10 cm trial

Packing study for `PCB-10x10-Trial.md`. Work-in-progress scripts; they read and write a scratch folder given as the first argument, not the project.

- `group.py`: sorts parts into blocks. `pk2.cpp` / `pk2.py`: packs the blocks by simulated annealing. `ck.py`: separate overlap check.
- `real.py`: moves the real pads to a floorplan and places the small parts, for the router in `../route`.
- `plan-*.txt`: block, x, y, width, height, side (0 top, 1 rear, 2 both), quarter turns. `T` on the first line is the shift of the fixed MPU block.
