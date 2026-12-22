"""Bit-exact check of hdl/tile.sv against an integer Python model (standard library + Icarus Verilog).

Run: python tile_test.py [frames]    Needs iverilog and vvp on PATH.
Program: four independent peak filters interleaved, a three-filter chain in a REP loop,
a min/max clipper and a gain that is driven into saturation.
"""
import math, os, random, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); HDL = os.path.join(HERE, "..", "hdl")
M36 = (1 << 36) - 1; LAT = 14
OPS = {n: i for i, n in enumerate("NOP LDA ADDA SUBA MUL MAC MSUB MAC2 MULG MACG RSB2 MINA MAXA REP HALT".split())}
IN, OUT = 992, 480

def sat(v): return max(-(1 << 35), min((1 << 35) - 1, v))
def rnd(acc): return sat((acc + (1 << 33)) >> 34)
def q(v, f): return sat(int(round(v * (1 << f))))
def peak(f0, Q, dB, fs=48000):
    A = 10 ** (dB / 40); g = math.tan(math.pi * f0 / fs); k = 1 / (Q * A); a1 = 1 / (1 + g * (g + k))
    return [q(a1, 34), q(g * a1, 34), q(g * g * a1, 34), q(k * (A * A - 1), 28)]

def svf(x, s, c, y, t):
    """10 instructions: x, y = data addresses, s = states, c = coefficients, t = two temporaries."""
    return [[("LDA", None, x, 0), ("SUBA", t, s + 1, 0)],
            [("MUL", None, s, c), ("MAC", t + 1, t, c + 1), ("RSB2", s, s, 0)],
            [("LDA", None, s + 1, 0), ("MAC2", None, s, c + 1), ("MAC2", s + 1, t, c + 2)],
            [("LDA", None, x, 0), ("MACG", y, t + 1, c + 3)]]

def enc(op, dst, a, b): return (dst is not None) << 35 | OPS[op] << 31 | (dst or 0) << 20 | a << 10 | b
NOP = ("NOP", None, 0, 0)

def schedule(chains):
    """Greedy: issue groups of instructions, earliest first, respecting write-to-read latency."""
    out = []; ready = {}; todo = [list(c) for c in chains]
    while any(todo):
        for c in todo:
            if c:
                g = c[0]; local = set(); ok = True
                for i, (op, d, a, b) in enumerate(g):
                    if len(out) + i < ready.get(a, 0): ok = False
                # svf group 3 needs the old s1, group 2 overwrites it: the write lands late, so order is safe
                if ok:
                    for op, d, a, b in g:
                        if d is not None: ready[d] = len(out) + LAT
                        out.append((op, d, a, b))
                    c.pop(0); break
        else: out.append(NOP)
    return out

def main():
    frames = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    random.seed(7); coef = []; chains = []; model = []
    def add(c): coef.extend(c); return len(coef) - len(c)
    # Groups 2 and 3 of an SVF both read the old s1; group 3 must be issued within LAT of group 2,
    # so it is merged with group 2 here.
    def merged(g): return [g[0], g[1] + g[2], g[3]]
    pars = [(20, 10, 6), (80, 1, -9), (1000, 2, 12), (9000, .7, -3)]
    for i, p in enumerate(pars):
        c = add(peak(*p)); chains.append(merged(svf(IN + i, 32 + 2 * i, c, OUT + i, 2 * i)))
    gain = add([q(100.0, 28)])
    chains.append([[("MULG", OUT + 5, IN + 1, gain)]])
    chains.append([[("LDA", 10, IN + 2, 0)], [("MINA", 11, 60, 0)], [("MAXA", OUT + 6, 61, 0)]])
    # MINA result is stored, but MAXA needs it in the accumulator again
    chains[-1] = [[("LDA", None, IN + 2, 0), ("MINA", 11, 60, 0)], [("LDA", None, 11, 0), ("MAXA", OUT + 6, 61, 0)]]
    prog = schedule(chains) + [NOP] * LAT
    # REP chain: temp 12 carries the signal; states at 64.., coefficients follow
    loop_c = len(coef); loop_p = [(100, 1, 4), (500, 3, -6), (4000, 1, 5)]
    for p in loop_p: add(peak(*p))
    prog += [("LDA", 12, IN, 0)] + [NOP] * (LAT - 4)
    body = schedule([merged(svf(12, 64, loop_c, 12, 13))]) + [NOP] * (LAT - 1)
    prog += [("REP", 4 << 5 | 2, len(body) - 1, len(loop_p) - 1), NOP, NOP, NOP] + body
    prog += [NOP] * LAT + [("LDA", OUT + 4, 12, 0), ("HALT", None, 0, 0)]
    lo, hi = q(-.25, 28), q(.25, 28); data = [(60, hi), (61, lo)]

    st = {}
    def f(x, key, c):
        s1, s2 = st.get(key, (0, 0)); a1, a2, a3, m = c
        v3 = rnd((x << 34) - (s2 << 34)); A1 = a1 * s1 + a2 * v3; v1 = rnd(A1)
        st[key] = (rnd(2 * A1 - (s1 << 34)), rnd((s2 << 34) + 2 * a2 * s1 + 2 * a3 * v3))
        return rnd((x << 34) + ((m * v1) << 6))
    xs, want = [], []
    for n in range(frames):
        x = [q(.4 * math.sin(2 * math.pi * w * n / 48000) + random.uniform(-.2, .2), 28) for w in (20, 80, 1000, 9000)]
        if n % 500 == 250: x = [q(random.choice((-120, 120)), 28) for _ in x]
        xs.append(x); y = [f(x[i], i, coef[4 * i:4 * i + 4]) for i in range(4)]
        v = x[0]
        for i in range(3): v = f(v, 9 + i, coef[loop_c + 4 * i:loop_c + 4 * i + 4])
        want.append(y + [v, rnd((x[1] * coef[gain]) << 6), max(min(x[2], hi), lo)])

    with tempfile.TemporaryDirectory() as d:
        P = lambda n: os.path.join(d, n).replace("\\", "/")
        cfg = [(0, i, enc(*p)) for i, p in enumerate(prog)] + [(1, a, v) for a, v in data] + \
              [(1, a, 0) for a in list(range(16)) + list(range(32, 40)) + list(range(64, 70))] + \
              [(2, i, v) for i, v in enumerate(coef)] + [(3, i, 512 | (3 + 5 * i) if i < 4 else 0) for i in range(32)]
        open(P("cfg.hex"), "w").write("\n".join(f"{s:x}{a:03x}{v & M36:09x}" for s, a, v in cfg))
        open(P("x.hex"), "w").write("\n".join(f"{v & M36:09x}" for x in xs for v in x))
        flen = len(prog) + (len(loop_p) - 1) * len(body) + 40
        open(P("tb.sv"), "w").write(f"""`timescale 1ns/1ns
module tb; logic clk=0, run=0, frame=0, we=0, bv=0; wire g=1'b0; always #5 clk=~clk;
logic [51:0] cf[{len(cfg)}]; logic [35:0] xm[{4 * frames}]; logic [51:0] w=0; logic [8:0] bs=0; logic [35:0] bd=0, od; logic [4:0] oa=0;
tile #(.ID(3)) u(.clk(clk),.run_i(run),.frame_i(frame),.coef_bank_i(g),.cfg_we(we),.cfg_tile(5'd3),.cfg_space(w[49:48]),.cfg_addr(w[46:36]),
 .cfg_data(w[35:0]),.bus_valid(bv),.bus_slot(bs),.bus_data(bd),.out_addr(oa),.out_data(od));
integer fo, n, i; initial begin
 $readmemh("{P('cfg.hex')}", cf); $readmemh("{P('x.hex')}", xm); fo=$fopen("{P('y.hex')}","w");
 for(i=0;i<64;i=i+1) u.inbuf[i]=0; // the first frame runs before any bus data has arrived
 repeat(4) @(negedge clk);
 for(i=0;i<{len(cfg)};i=i+1) begin w=cf[i]; we=1; @(negedge clk); end we=0; repeat(4) @(negedge clk); run=1; repeat(4) @(negedge clk);
 for(n=0;n<{frames + 2};n=n+1) begin
  frame=1; @(negedge clk); frame=0;
  for(i=0;i<{flen};i=i+1) begin
   bv=(i>=7 && i<39); bs=i-7; bd = (i>=10 && i<=25 && (i-10)%5==0 && n<{frames}) ? xm[4*n+(i-10)/5] : 36'hABCDE1234;
   if(i>=1 && i<8) oa=i-1; if(i>=2 && i<9 && n>=2) $fwrite(fo,"%h\\n",od);
   @(negedge clk); end end $fclose(fo); $finish; end endmodule""")
        subprocess.run(["iverilog", "-g2012", "-o", P("t.vvp"), P("tb.sv"), os.path.join(HDL, "tile.sv"), os.path.join(HDL, "mul36.sv")], check=True)
        subprocess.run(["vvp", "-n", P("t.vvp")], check=True, stdout=subprocess.DEVNULL)
        got = open(P("y.hex")).read().split()
    names = ["peak20", "peak80", "peak1k", "peak9k", "rep-chain", "saturate", "clip"]; bad = 0
    for i, g in enumerate(got):
        n, ch = divmod(i, 7); e = f"{want[n][ch] & M36:09x}"
        if g != e:
            bad += 1
            if bad <= 8: print("MISMATCH frame", n, names[ch], "got", g, "want", e)
    print(f"{len(got)} outputs, {frames} frames, program {len(prog)} words, {bad} mismatches")
    sys.exit(bad > 0 or len(got) != 7 * frames)

if __name__ == "__main__":
    main()
