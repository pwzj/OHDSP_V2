"""FPGA pin plan for the OHDSP Tile DSP board, revision A (LFE5U-85F or -45F, caBGA-381).

  python hdl/boards/reva_pins.py            rewrites FPGA-Pins-RevA.csv and hdl/boards/reva.lpf
  python hdl/boards/reva_pins.py --check    also places and routes a test design on both FPGAs (needs the OSS CAD Suite)

Change the plan here, never in the two generated files. Any signal may move to another pin of the same bank to suit the PCB,
except the clocks, which must stay on PCLKT pins."""
import csv, glob, json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
exe = shutil.which("nextpnr-ecp5")
DB = os.environ.get("TRELLIS_DB") or (os.path.join(os.path.dirname(exe), "..", "share", "trellis", "database", "ECP5") if exe else None)
if not DB or not os.path.isdir(DB): sys.exit("put the OSS CAD Suite's bin folder on the PATH, or set TRELLIS_DB")

def load(dev):
    j = json.load(open(os.path.join(DB, dev, "iodb.json"))); meta = {(m["row"], m["col"], m["pio"]): m for m in j["pio_metadata"]}
    return {b: meta[p["row"], p["col"], p["pio"]] for b, p in j["packages"]["CABGA381"].items()}
P85, P45 = load("LFE5U-85F"), load("LFE5U-45F")
COMMON = {b: m for b, m in P85.items() if b in P45 and P45[b]["bank"] == m["bank"] and P45[b].get("function") == m.get("function")}
xy = lambda b: (int(b[1:]), "ABCDEFGHJKLMNPRTUVWY".index(b[0]))

# Balls chosen by the PCB layout (DEV-DSP-ECP5-RevA/pcb/pinopt.py). They take priority over the choices below
LJ = os.path.join(HERE, "reva_layout_pins.json"); LAYOUT = json.load(open(LJ)) if os.path.exists(LJ) else {}
plan = []                                                 # name, ball, direction, pull, drive, sheet, note
def put(name, ball, d, sheet, note="", pull="NONE", drive=8):
    ball = LAYOUT.get(name, ball)
    assert ball in COMMON, f"{ball} is not the same on both FPGAs"
    assert ball not in [p[1] for p in plan], f"{ball} used twice"; plan.append((name, ball, d, pull, drive, sheet, note))
def near(names, banks, ref, sheet, **k):
    """Puts signals on the free ordinary pins closest to a ball"""
    for n, d, note in names:
        if n in LAYOUT: put(n, LAYOUT[n], d, sheet, note, **k); continue
        free = [b for b, m in COMMON.items() if m["bank"] in banks and not m.get("function") and b not in [p[1] for p in plan] and b not in LAYOUT.values()]
        x0, y0 = xy(ref); put(n, min(free, key=lambda b: ((xy(b)[0]-x0)**2 + (xy(b)[1]-y0)**2, b)), d, sheet, note, **k)

# Off-board signals sit on banks 0 and 1. The left and right banks must not be driven while this board is off (data sheet 3.6)
for n, ball in enumerate(("A10", "B11", "B12", "D11"), 1):
    put(f"i2s{n}_bclk", ball, "io", "I2S_Headers", "clock-capable pin, so the port can also be a slave", "DOWN")
for n, ball in enumerate(("A10", "B11", "B12", "D11"), 1):
    near([(f"i2s{n}_lrck", "io", "")] + [(f"i2s{n}_sd[{i}]", "io", "input or output") for i in range(4)], [0 if n < 3 else 1], ball, "I2S_Headers", pull="DOWN")
put("mclk_ext", "A6", "in", "I2S_Headers", "clock from I2S header 1, link not fitted; PLL input pin", "DOWN")
near([("host_sck", "in", "SPI from the Streamer"), ("host_mosi", "in", ""), ("host_miso", "out", "high-impedance when not selected"), ("host_csn", "in", "")],
     [0], "A4", "Control", pull="UP")
near([("aud_mute", "out", "high = muted; 2.2k pull-up keeps it muted while the FPGA loads")], [0], "A4", "Control", drive=8)
near([(f"exp[{i}]", "io", "expansion header") for i in range(8)], [1], "A17", "Control", pull="DOWN")
# V1-style headers: one data line each. Added last, so that no earlier pin moved. The clock pins of these banks are taken, so
# the bit clocks use GR_PCLK pins: this board supplies the clocks, and a slave port would need its own logic
for n, bank, ball in ((5, 0, "B10"), (6, 0, "A9"), (7, 1, "D12"), (8, 1, "E12")):
    put(f"i2s{n}_bclk", ball, "io", "I2S_Headers", "this board supplies the clock", "DOWN")
for n, bank, ball in ((5, 0, "B10"), (6, 0, "A9"), (7, 1, "D12"), (8, 1, "E12")):
    near([(f"i2s{n}_lrck", "io", ""), (f"i2s{n}_sd", "io", "input or output")], [bank], ball, "I2S_Headers", pull="DOWN")
put("i2s_rstn", "B6", "out", "I2S_Headers", "reset for all I2S headers, through a buffer; its 10k pull-down holds reset while the FPGA loads", "DOWN", 4)

# On-board signals
put("mclk", "G2", "in", "Clocks", "22.5792 or 24.576 MHz. Same pin as the ULX3S clock")
near([("mcu_rx", "in", "from STM32 PA9, or the serial header"), ("mcu_tx", "out", "to STM32 PA10"), ("mcu_irq", "out", "to STM32 PC6"), ("mcu_mute_req", "in", "from STM32 PC7"),
      ("mcu_sck", "in", "spare fast link, STM32 PA5"), ("mcu_miso", "out", "STM32 PA6"), ("mcu_mosi", "in", "STM32 PA7"), ("mcu_csn", "in", "STM32 PA15")],
     [6], "N1", "Controller", pull="UP", drive=4)
near([(f"led[{i}]", "out", "") for i in range(4)], [7], "D3", "Control", drive=4)

near([("sdram_clk", "out", "drive with an output register, 33R in series")], [2], "G20", "SDRAM", drive=8)
near([("sdram_cke", "out", ""), ("sdram_csn", "out", ""), ("sdram_rasn", "out", ""), ("sdram_casn", "out", ""), ("sdram_wen", "out", "")] +
     [(f"sdram_ba[{i}]", "out", "") for i in range(2)] + [(f"sdram_a[{i}]", "out", "") for i in range(13)], [2], "G20", "SDRAM", drive=4)
near([("sdram_dqm[0]", "out", ""), ("sdram_dqm[1]", "out", "")] + [(f"sdram_dq[{i}]", "io", "") for i in range(16)], [3], "P20", "SDRAM", drive=4)

# Flash data pins are used for loading, then belong to the design. The flash clock is the dedicated CCLK ball (USRMCLK in the design)
for n, b, d, note in (("flash_csn", "R2", "out", "CSSPIN"), ("flash_mosi", "W2", "io", "IO0"), ("flash_miso", "V2", "io", "IO1"),
                      ("flash_wpn", "Y2", "io", "IO2"), ("flash_holdn", "W1", "io", "IO3")):
    put(n, b, d, "FPGA_Config", note, "UP", 8)

# The two audio clocks use the same PLL settings: x 4, internal clock x 24
# MASTER_SPI_PORT must be DISABLE, or the design cannot drive the flash clock after loading. The FPGA still loads from flash
FIXED = """BLOCK RESETPATHS;
BLOCK ASYNCPATHS;
SYSCONFIG CONFIG_IOVOLTAGE=3.3 COMPRESS_CONFIG=ON MCCLK_FREQ=19.4 SLAVE_SPI_PORT=DISABLE MASTER_SPI_PORT=DISABLE SLAVE_PARALLEL_PORT=DISABLE;
FREQUENCY PORT "mclk" 24.576 MHZ;
"""
def write():
    sel = sorted(plan, key=lambda p: (p[5], plan.index(p)))
    with open(os.path.join(ROOT, "FPGA-Pins-RevA.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow("Sheet Signal Ball Bank Direction Pull Drive_mA Pin_function Note".split())
        for n, b, d, pull, drv, sh, note in sel:
            w.writerow([sh, n, b, COMMON[b]["bank"], d, pull, drv if d != "in" else "", COMMON[b].get("function") or "", note])
    with open(os.path.join(HERE, "reva.lpf"), "w", newline="\n") as f:
        f.write("# Generated by reva_pins.py - do not edit\n" + FIXED)
        for n, b, d, pull, drv, *_ in sel:
            f.write(f'LOCATE COMP "{n}" SITE "{b}";\nIOBUF PORT "{n}" IO_TYPE=LVCMOS33 PULLMODE={pull}' + (f" DRIVE={drv}" if d != "in" else "") + ";\n")
    use = {}
    for p in plan: use[COMMON[p[1]]["bank"]] = use.get(COMMON[p[1]]["bank"], 0) + 1
    print(f"{len(plan)} pins; per bank: " + ", ".join(f"{b}: {use.get(b, 0)}/{sum(m['bank'] == b for m in COMMON.values())}" for b in (0, 1, 2, 3, 6, 7, 8)))

def check():
    """Every pin is used in its real direction and every port clock drives logic, so illegal pins or clocks fail"""
    ports = {}
    for n, b, d, *_ in plan:
        base, _, i = n.partition("["); ports.setdefault(base, [d, 0]); ports[base][1] += 1
    v = "module t(" + ", ".join(f"{dict(io='inout', out='output')[d] if d != 'in' else 'input'} {f'[{c-1}:0] ' if c > 1 else ''}{n}" for n, (d, c) in ports.items()) + ");\n"
    v += "wire fb, fast, lock; reg [7:0] c = 0; reg x = 0;\n(* FREQUENCY_PIN_CLKI=\"24.576\", FREQUENCY_PIN_CLKOP=\"98.304\", ICP_CURRENT=\"12\", LPF_RESISTOR=\"8\" *)\n"
    v += "EHXPLLL #(.CLKI_DIV(1), .CLKFB_DIV(4), .CLKOP_DIV(6), .CLKOP_ENABLE(\"ENABLED\"), .CLKOP_CPHASE(5), .FEEDBK_PATH(\"CLKOP\")) p(.CLKI(mclk), .CLKFB(fast), .CLKOP(fast), .LOCK(lock), .RST(1'b0), .STDBY(1'b0));\n"
    v += "always @(posedge fast) c <= c + lock;\n"
    ins = []
    for n, (d, c) in ports.items():
        for i in range(c):
            s = f"{n}[{i}]" if c > 1 else n
            if d == "out": v += f"reg o_{n}_{i} = 0; always @(posedge fast) o_{n}_{i} <= x ^ c[{i % 8}]; assign {s} = o_{n}_{i};\n"
            elif d == "io": v += f"assign {s} = c[{i % 8}] ? x : 1'bz;\n"
            if d != "out" and n != "mclk": ins.append(s)
    for k in range(1, 5): v += f"reg [63:0] b{k} = 0; always @(posedge i2s{k}_bclk) b{k} <= {{b{k}[62:0], i2s{k}_sd[0]}};\n"
    v += "reg mc = 0; always @(posedge mclk_ext) mc <= !mc; wire fc = c[7]; USRMCLK u(.USRMCLKI(fc), .USRMCLKTS(1'b0));\n"
    v += "always @(posedge fast) x <= ^{" + ", ".join(ins) + ", b1[63], b2[63], b3[63], b4[63], mc};\nendmodule\n"
    d = tempfile.mkdtemp(); open(d + "/t.v", "w").write(v)
    subprocess.run(["yosys", "-q", "-p", "read_verilog t.v; synth_ecp5 -top t -json t.json"], cwd=d, check=True)
    ok = True
    for dev in ("85", "45"):
        r = subprocess.run(["nextpnr-ecp5", f"--{dev}k", "--package", "CABGA381", "--speed", "6", "--json", "t.json", "--lpf", os.path.join(HERE, "reva.lpf"),
                            "--textcfg", f"t{dev}.cfg", "--seed", "1"], cwd=d, capture_output=True, text=True)
        bad = [l for l in r.stderr.splitlines() if "ERROR" in l or ("Warning" in l and "requency" not in l)]
        glob_ = [l.split("promoting clock net ")[1].split(" to")[0] for l in r.stderr.splitlines() if "promoting clock net" in l]
        packed = r.returncode == 0 and subprocess.run(["ecppack", "--compress", f"t{dev}.cfg", f"t{dev}.bit"], cwd=d).returncode == 0
        clocks = all(f"i2s{k}_bclk" in " ".join(glob_) for k in range(1, 5)); packed &= clocks; ok &= packed; print(f"LFE5U-{dev}F: {'ok, routed and packed' if packed else 'FAILED'}; global clocks: {', '.join(glob_)}"); print("\n".join(bad[:8] or ([] if packed else r.stderr.splitlines()[-12:])))
    sys.exit(not ok)
write()
if "--check" in sys.argv: check()
