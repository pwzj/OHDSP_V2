"""Simulates the leg with KiCad's own ngspice and prints the results. Run with KiCad's Python (it has numpy):

  "C:/Program Files/KiCad/10.0/bin/python.exe" gen/run_sim.py

The netlist is exported from Simulation/VOL-DISCRETE-Leg.kicad_sch each time, so edits made in KiCad are simulated too.
"""
import ctypes as C, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import values as V
KBIN = os.environ.get('KICAD_BIN', r'C:\Program Files\KiCad\10.0\bin')
SCH = os.path.join(HERE, '..', 'Simulation', 'VOL-DISCRETE-Leg.kicad_sch')
db = lambda x: 20 * np.log10(np.abs(x))


# ------------------------------------------------------------------ ngspice in a child process
class Cpx(C.Structure): _fields_ = [('r', C.c_double), ('i', C.c_double)]
class Vec(C.Structure): _fields_ = [('name', C.c_char_p), ('type', C.c_int), ('flags', C.c_short), ('re', C.POINTER(C.c_double)), ('cx', C.POINTER(Cpx)), ('n', C.c_int)]

def child(job):
    j = json.load(open(job)); os.add_dll_directory(KBIN); os.chdir(KBIN)
    ng = C.CDLL(os.path.join(KBIN, 'ngspice.dll')); log = []
    SC = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p); EX = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
    cb = SC(lambda s, i, u: (log.append(s.decode(errors='replace')), 0)[1]); st = SC(lambda s, i, u: 0); ex = EX(lambda *a: 0)
    ng.ngSpice_Init(cb, st, ex, None, None, None, None); ng.ngGet_Vec_Info.restype = C.POINTER(Vec)
    lines = [l.encode() for l in j['net'].splitlines()]
    if ng.ngSpice_Circ((C.c_char_p * (len(lines) + 1))(*lines, None)): log.append('stderr Error: circuit refused')
    def vec(n):
        p = ng.ngGet_Vec_Info(n.encode())
        if not p or p.contents.n < 1: raise RuntimeError(f'no vector {n}\n' + '\n'.join(log[-25:]))
        v = p.contents
        return np.array([complex(v.cx[k].r, v.cx[k].i) for k in range(v.n)]) if v.cx else np.ctypeslib.as_array(v.re, (v.n,)).copy()
    out = {}
    for tag, cmds, vecs in j['runs']:
        for c in cmds: ng.ngSpice_Command(c.encode())
        for v in vecs: out[f'{tag}|{v}'] = vec(v)
        ng.ngSpice_Command(b'destroy all')
    np.savez(j['out'], log=np.array([l for l in log if re.search('error|warning|aborted|singular', l, re.I)]), **out)
    sys.stdout.flush(); os._exit(0)

TMP = tempfile.mkdtemp(prefix='volsim')
def spice(name, net, runs):
    p = os.path.join(TMP, name + '.json'); o = os.path.join(TMP, name + '.npz')
    json.dump({'net': net, 'runs': runs, 'out': o}, open(p, 'w'))
    r = subprocess.run([sys.executable, __file__, '--child', p], capture_output=True, text=True, timeout=300)
    if not os.path.exists(o): raise RuntimeError(f'{name}: ' + r.stderr[-1500:] + r.stdout[-500:])
    d = np.load(o); LOG.update(d['log'].tolist())
    return {k: d[k] for k in d.files if k != 'log'}
LOG = set()

def netlist():
    p = os.path.join(TMP, 'leg.cir')
    subprocess.run([os.path.join(KBIN, 'kicad-cli.exe'), 'sch', 'export', 'netlist', '--format', 'spice', '-o', p, SCH], check=True, capture_output=True)
    s = open(p, encoding='utf8').read()
    s = re.sub(r'(?m)^\.tran.*\n', '', s)
    return re.sub(r'(?m)^\.include "(.*)"$', lambda m: open(m[1], encoding='utf8').read(), s)

def setp(s, **k):
    for a, b in k.items():
        s, n = re.subn(rf'(\.param[^\n]*\b{a}=)[^\s]+', lambda m: m[1] + str(b), s)
        if n != 1: raise RuntimeError(f'parameter {a} found {n} times')
    return s
def source(s, wave):
    s, n = re.subn(r'(?m)^V1 .*$', f'V1 Net-_R1-Pad1_ GND {wave}', s); assert n == 1
    return s
def direct(s):
    """C1 replaced by a short, so a run can start in the middle of a signal"""
    s, n = re.subn(r'(?m)^C1 (Net\S+) (Net\S+).*$', r'R1x \1 \2 1m', s); assert n == 1
    return s


def main():
    net = netlist(); chunks = lambda l, n: [l[i::n] for i in range(n)]; W = 8
    code = lambda n: f'alter v.x1.vn0 dc = {n}'
    jobs = {}
    ac = [[str(n), [code(n), 'ac lin 1 1k 1k'], ['v(/out)']] for n in range(121)]
    ac += [['m20', [code(120), 'ac lin 1 20k 20k'], ['v(/out)']]]
    ac += [[f'f{n}', [code(n), 'ac dec 40 1 30meg'], ['frequency', 'v(/out)']] for n in (0, 1, 19, 20, 60, 119)]
    jobs['ac'] = (net, ac)
    NC = (0, 10, 19, 20, 40, 60, 80, 119, 120)
    jobs['noise'] = (net, [[str(n), [code(n), 'noise v(/out) v1 dec 30 20 20k'], ['onoise_total']] for n in NC])
    # distortion: 1 kHz, tight tolerances, last 2 of 6 cycles
    TH = [(n, a, rk) for n in (0, 9, 19, 40) for a in (1.4, 2.1) for rk in ((0.5, 0.1), (0, 0))]
    for n, a, rk in TH:
        s = source(setp(net, N0=n, N1=n, TSTEP=1, RK1=rk[0], RK2=rk[1]), f'DC 0 SIN(0 {a} 1k)')
        s = s.replace('.end\n', '.options reltol=1e-7 abstol=1e-14 vntol=1e-10\n.end\n') if s.endswith('.end\n') else s + ''
        jobs[f'thd{n}_{a}_{rk[0]}'] = (s, [['t', ['tran 0.5u 6m 4m 0.5u'], ['time', 'v(/out)']]])
    # volume steps: every 0.5 dB step both ways, plus mute, with the signal at its positive peak and with no signal
    st = [(n, n + 1) for n in range(119)] + [(n + 1, n) for n in range(119)] + [(0, 120), (120, 0), (60, 120), (120, 60)]
    for kind, dc in (('peak', 1.4), ('quiet', 0)):
        for i, c in enumerate(chunks(st, W)):
            s = direct(source(setp(net, TSTEP='5u', TDC=0), f'DC {dc}'))
            jobs[f'step_{kind}{i}'] = (s, [[f'{a}>{b}', [code(a), f'alter v.x1.vn1 dc = {b}', 'tran 10n 15u 0 10n'], ['time', 'v(/out)']] for a, b in c])
    with ThreadPoolExecutor(W) as ex:
        R = dict(zip(jobs, ex.map(lambda k: spice(k, *jobs[k]), jobs)))
    res = {}

    g = np.array([R['ac'][f'{n}|v(/out)'][0] for n in range(121)]); d = db(g[:120]); e = d - d[0] + np.arange(120) / 2; sp = -np.diff(d)
    model = np.array([db(V.fine_gain(a) * V.coarse_gain(b)) for a, b in V.table()[:120]])
    print(f'GAIN  code 0: {d[0]:.3f} dB. Steps {sp.min():.3f} to {sp.max():.3f} dB. Error relative to code 0: {e.min():+.3f} to {e.max():+.3f} dB')
    print(f'      SPICE against the formula in values.py: {np.abs((d - d[0]) - (model - model[0])).max():.4f} dB worst difference')
    print(f'      mute: {db(g[120]):.0f} dB at 1 kHz, {db(R["ac"]["m20|v(/out)"][0]):.0f} dB at 20 kHz (no board leakage modelled)')
    for n in (0, 1, 19, 20, 60, 119):
        f, h = R['ac'][f'f{n}|frequency'].real, db(R['ac'][f'f{n}|v(/out)']); ref = np.interp(1000, f, h)
        print(f'FREQ  {-n/2:6.1f} dB: 20 Hz {np.interp(20, f, h)-ref:+.3f}, 20 kHz {np.interp(20e3, f, h)-ref:+.3f} dB, peak {h.max()-ref:+.3f} dB, -3 dB at {f[(h > ref-3).nonzero()[0][-1]]/1e3:.0f} kHz')
    for n in NC:
        print(f'NOISE {"mute" if n == 120 else f"{-n/2:.1f} dB":>8}: {R["noise"][f"{n}|onoise_total"][0].real*1e6:.2f} uV rms, 20 Hz - 20 kHz')
    for n, a, rk in TH:
        r = R[f'thd{n}_{a}_{rk[0]}']; t, v = r['t|time'], r['t|v(/out)']; w = 2 * np.pi * 1000
        x = (t - t.mean()) / np.ptp(t)
        M = np.column_stack([x ** k for k in range(4)] + [q(w * h * t) for h in range(1, 11) for q in (np.sin, np.cos)])
        c = np.linalg.lstsq(M, v, rcond=None)[0][4:].reshape(-1, 2); h = np.hypot(*c.T); thd = np.sqrt((h[1:] ** 2).sum()) / h[0]
        print(f'THD   {-n/2:6.1f} dB, {a} V peak in, {"switch model" if rk[0] else "constant Ron (numerical floor)"}: {thd*100:.6f} % ({db(thd):.0f} dB)')
    for kind in ('peak', 'quiet'):
        tot = []
        for i in range(W):
            for key, _, _ in jobs[f'step_{kind}{i}'][1]:
                r = R[f'step_{kind}{i}']; t, v = r[key + '|time'], r[key + '|v(/out)']
                a, b = np.interp(4.9e-6, t, v), v[-1]; k = t > 4.9e-6; t, v = t[k], v[k]
                over = np.maximum(v - max(a, b), 0) + np.maximum(min(a, b) - v, 0)
                ideal = np.where(t < 5.3e-6, a, b); area = np.sum((v - ideal)[1:] * np.diff(t))
                late = np.abs(v - b) > max(1e-6, .001 * abs(b - a)) + 2e-6
                tot.append((over.max(), abs(area) * 4e4, abs(b - a), t[late][-1] - 5e-6 if late.any() else 0, key))
        small = [x for x in tot if '120' not in x[4]]
        o, ar = max(small), max(small, key=lambda x: x[1])
        print(f'STEP  {kind}: 238 half-dB steps, both stages switched together. Largest excursion beyond the two levels {o[0]*1e3:.2f} mV ({o[4]}); largest in the audio band about {ar[1]*1e6:.1f} uV ({ar[4]}); '
              f'largest level change {max(x[2] for x in small)*1e3:.3f} mV; settled within {max(x[3] for x in small)*1e6:.1f} us')
        au = np.array([x[1] for x in small]) * 1e6; wrap = np.array([sorted(int(q) for q in x[4].split('>'))[1] % 20 == 0 for x in small])
        print(f'      audio band, median {np.median(au[~wrap]):.0f} uV and worst {au[~wrap].max():.0f} uV for ordinary steps; worst {au[wrap].max():.0f} uV where the 10 dB range changes')
        for x in tot:
            if '120' in x[4]: print(f'      mute {x[4]}: excursion {x[0]*1e3:.2f} mV, level change {x[2]*1e3:.3f} mV')

    # resistor tolerance and switch spread: formula, checked against SPICE above
    rng = np.random.default_rng(1); worst, lo, hi, pair = [], [], [], []
    def unit():
        r = lambda x: x * (1 + rng.uniform(-.001, .001)); chip = rng.uniform(5, 9)
        sw = lambda: [chip + rng.uniform(-.39, .39) for _ in range(6)]; fr, cr, fs, cs = [r(x) for x in V.FINE], [r(x) for x in V.COARSE], sw(), sw(); r0, a, b = r(V.FINE0), r(V.RF), r(V.RF)
        gain = lambda m, R, s, q: sum(q / (x + y) for k, (x, y) in enumerate(zip(R, s)) if m >> k & 1)
        return np.array([db((a / r0 + gain(m, fr, fs, a)) * gain(c, cr, cs, b)) for m, c in V.table()[:120]])
    U = [unit() for _ in range(400)]
    for u in U:
        worst.append(np.abs(u - u[0] + np.arange(120) / 2).max()); s = -np.diff(u); lo.append(s.min()); hi.append(s.max())
    pair = [np.abs(a - b).max() for a, b in zip(U[::2], U[1::2])]
    print(f'SPREAD 400 random legs, 0.1 % resistors, Ron 5 to 9 ohm: worst error {max(worst):.3f} dB, steps {min(lo):.3f} to {max(hi):.3f} dB, '
          f'mismatch between two legs {np.median(pair):.3f} dB typical, {max(pair):.3f} dB worst')
    if LOG: print('NGSPICE MESSAGES', *sorted(LOG)[:15], sep='\n  ')


if __name__ == '__main__':
    child(sys.argv[2]) if sys.argv[1:2] == ['--child'] else main()
