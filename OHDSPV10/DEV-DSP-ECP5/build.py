"""Builds a Tile DSP FPGA image: synthesis, place and route with several seeds, then packing.

  python build.py                                  ULX3S-85F, 16 tiles
  python build.py --device 45 --tiles 12           ULX3S-45F
  python build.py --board timing --tiles 18        timing check of the DSP alone, no board

Needs the OSS CAD Suite on the PATH. Results go to build/<name>/. Each seed takes 5 to 15 minutes and about 1.5 GB of RAM.
nextpnr sometimes hangs, or loops on the last few connections, so runs are watched, stopped and replaced by another seed."""
import argparse, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); HDL = os.path.join(HERE, "hdl").replace("\\", "/")
CORE = ["mul36.sv", "tile.sv", "dsp_core.sv", "control.sv", "dsp_system.sv"]
BOARDS = {"ulx3s": ("ulx3s_top", CORE + ["audio_ports.sv", "boards/ulx3s.sv"], "boards/ulx3s.lpf", 98.333),
          "timing": ("timing_top", CORE, "timing.lpf", 98.304)}
LIMIT, QUIET, LOOP = 1500, 120, 60                       # seconds: whole run, no output, no connections finished near the end

class Run:
    def __init__(self, a, out, lpf, seed):
        self.seed, self.log, self.cfg = seed, f"{out}/seed{seed}.log", f"{out}/seed{seed}.cfg"
        cmd = ["nextpnr-ecp5", f"--{a.device}k", "--package", "CABGA381", "--speed", "6", "--json", f"{out}/design.json", "--lpf", lpf,
               "--timing-allow-fail", "--seed", str(seed), "--textcfg", self.cfg]
        if a.board == "timing": cmd.append("--lpf-allow-unconstrained")
        if not a.no_floorplan: cmd += ["--pre-place", HDL + "/floorplan.py"]
        self.f = open(self.log, "w"); self.start = self.moved = time.time(); self.left = None; self.size = 0; self.grew = self.start
        self.p = subprocess.Popen(cmd, stdout=self.f, stderr=subprocess.STDOUT)

    def poll(self):
        """None while running, otherwise (MHz or None, message)"""
        now = time.time(); code = self.p.poll()
        if code is None:
            why = None; size = os.path.getsize(self.log)
            if size != self.size: self.size, self.grew = size, now
            with open(self.log, "rb") as f:
                f.seek(max(0, size - 400)); tail = f.read().decode(errors="replace")
            m = re.findall(r"^Info:\s+\d+ \|[^|]*\|[^|]*\|\s*(\d+)\|", tail, re.M)
            if m:
                if self.left is None or int(m[-1]) < self.left: self.left, self.moved = int(m[-1]), now
                if self.left < 100 and now - self.moved > LOOP: why = f"looping on the last {self.left} connections"
            if now - self.grew > QUIET: why = "hung"
            if now - self.start > LIMIT: why = "too slow"
            if not why: return None
            self.p.kill(); self.p.wait(); self.f.close(); return None, "stopped: " + why
        self.f.close(); text = open(self.log, errors="replace").read()
        clocks = re.findall(r"Max frequency for clock\s+'([^']*)': ([\d.]+) MHz", text)
        # The last report is the one after routing. The core clock is the net named clk, not the board oscillator
        core = [float(f) for n, f in clocks if "25mhz" not in n]
        if code or not core: return None, "failed, see " + self.log
        return core[-1], f"{core[-1]:.1f} MHz"

def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    q.add_argument("--board", choices=BOARDS, default="ulx3s"); q.add_argument("--device", choices=["85", "45"], default="85")
    q.add_argument("--tiles", type=int, default=16); q.add_argument("--jobs", type=int, default=2, help="runs at the same time")
    q.add_argument("--seeds", type=int, default=6, help="most seeds to try"); q.add_argument("--no-floorplan", action="store_true")
    q.add_argument("--margin", type=float, default=5, help="stop early once a seed is this many %% faster than needed")
    a = q.parse_args()
    for t in ("yosys", "nextpnr-ecp5", "ecppack"):
        if not shutil.which(t): sys.exit(f"{t} not found: put the OSS CAD Suite's bin and lib folders on the PATH")
    top, files, lpf, need = BOARDS[a.board]
    name = f"{a.board}-{a.device}f-{a.tiles}t"; out = os.path.join(HERE, "build", name).replace("\\", "/"); os.makedirs(out, exist_ok=True)
    print(f"{name}: synthesis, about a minute", flush=True)
    # Tiles are kept apart while optimising (keep_hierarchy in tile.sv), then the finished netlist is joined up
    script = f"read_verilog -sv -DSYNTHESIS {' '.join(files)}; chparam -set TILES {a.tiles} {top}; synth_ecp5 -abc9 -top {top}; " \
             f"setattr -mod -unset keep_hierarchy *; flatten; stat; write_json {os.path.relpath(out, HDL)}/design.json".replace("\\", "/")
    with open(out + "/synth.log", "w") as f:
        if subprocess.run(["yosys", "-p", script], cwd=HDL, stdout=f, stderr=subprocess.STDOUT).returncode: sys.exit(f"synthesis failed, see {out}/synth.log")
    seeds = iter(range(1, a.seeds + 1)); runs = []; best = None; done = False
    print("place and route", flush=True)
    try:
        while True:
            while len(runs) < a.jobs and not done:
                s = next(seeds, None)
                if s is None: break
                runs.append(Run(a, out, f"{HDL}/{lpf}", s))
            if not runs: break
            time.sleep(2)
            for r in runs[:]:
                res = r.poll()
                if res is None: continue
                runs.remove(r); mhz, text = res
                print(f"  seed {r.seed}: {text}, {(time.time() - r.start) / 60:.0f} min", flush=True)
                if mhz and (best is None or mhz > best[0]): best = (mhz, r)
                if mhz and mhz >= need * (1 + a.margin / 100): done = True
            if done: break
    finally:
        for r in runs: r.p.kill(); r.p.wait(); r.f.close()
    if not best: sys.exit("no seed finished")
    mhz, r = best; bit = f"{out}/{name}.bit"
    if mhz < need: sys.exit(f"too slow: best is {mhz:.1f} MHz and {need} MHz is needed. Try more --seeds or fewer --tiles")
    subprocess.run(["ecppack", "--compress", r.cfg, bit], check=True)
    print(f"{bit}\n{os.path.getsize(bit) / 1e6:.2f} MB, {mhz:.1f} MHz ({(mhz / need - 1) * 100:.0f} % more than needed)")

if __name__ == "__main__":
    main()
