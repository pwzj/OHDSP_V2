"""Simulates both legs of one differential channel, with part mismatch. Run with KiCad's Python, like run_sim.py:

  python gen/run_pair.py sweep     which delay between fine and coarse stage gives the smallest click
  python gen/run_pair.py           every volume step with the best delays (DOWN, UP below), noise and distortion

Both legs are copies of the leg in Simulation/VOL-DISCRETE-Leg.kicad_sch. No figure for mismatch between switches of one
chip was found in the data sheet, so the spreads below are assumptions.
"""
import re, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import run_sim as R

W = 8
DOWN, UP = '0.2u', '0.45u'               # coarse stage switches this much after the fine stage, for quieter and louder steps
SHARED = dict(q=.10, t=.03, chip=.15)      # same bit of both legs in one chip: charge +/-10 %, delay +/-3 %, chips differ by 15 % in delay
APART = dict(q=.30, t=.03, chip=.15)       # each leg has its own chips: delay differs by the chip spread, charge +/-30 %


def pair(net, seed=None, layout='shared', dc=None, sine=None):
    """netlist with legs P and N on opposite signals, one controller and one supply"""
    j = net.rindex('\n.ends') + 7
    head, body = net[:j], net[j:].replace('.end\n', '')
    head += '\n'.join(re.findall(r'(?m)^\.param.*$', body)) + '\n'
    body = [l for l in body.splitlines() if l and not l.startswith('.')]
    shared = [l for l in body if re.match(r'(V2|V3|X1) ', l)]
    legs = [l for l in body if not re.match(r'(V1|V2|V3|X1) ', l)]
    spread = SHARED if layout == 'shared' else APART
    rng = np.random.default_rng(seed); u = lambda x: rng.uniform(-x, x) if seed is not None else 0
    chips = {}
    def k(leg, ref, n):
        c = chips.setdefault((ref, leg if layout == 'apart' else ''), u(spread['chip']))
        return f' KQ{n}={1 + u(spread["q"]):.4f} KT{n}={(1 + c) * (1 + u(spread["t"])):.4f}'
    out = [head]
    globs = {'/A%d' % n for n in range(1, 7)} | {'/B%d' % n for n in range(1, 7)} | {'GND', '+5VA', '-5VA'}
    for leg in 'PN':
        for l in legs:
            w = l.split(); n = {'R': 2, 'C': 2}.get(w[0][0], len(w) - 2)
            w[1:n + 1] = [x if x in globs else x + '_' + leg for x in w[1:n + 1]]
            if w[0] == 'C1' and sine is None: w = ['R1x'] + w[1:3] + ['1m']
            w[0] += '_' + leg
            out.append(' '.join(w) + (''.join(k(leg, l.split()[0], n) for n in range(1, 5)) if 'ADG1434' in l else ''))
        a = '1' if leg == 'P' else '-1'
        wave = f'DC {float(a) * dc}' if sine is None else f'DC 0 SIN(0 {float(a) * sine} 1k)'
        out.append(f'V1_{leg} Net-_R1-Pad1__{leg} GND {wave} AC {float(a) / 2}')
    return '\n'.join(out + shared + ['Ediff diff 0 /OUT_P /OUT_N 1', '.end']) + '\n'


def click(r, key):
    """(largest excursion beyond both levels, audio-band peak, level change) of the differential output, volts"""
    t, v = r[key + '|time'], r[key + '|v(diff)']
    a, b = np.interp(4.9e-6, t, v), v[-1]; k = t > 4.9e-6; t, v = t[k], v[k]
    over = np.maximum(v - max(a, b), 0) + np.maximum(min(a, b) - v, 0)
    area = np.sum((v - np.where(t < 5.3e-6, a, b))[1:] * np.diff(t))
    return over.max(), abs(area) * 4e4, abs(b - a)

def steps(st, **extra):
    return [[f'{a}>{b}', [f'alter v.x1.vn0 dc = {a}', f'alter v.x1.vn1 dc = {b}', 'tran 20n 15u 0 20n'], ['time', 'v(diff)']] for a, b in st]
WRAP = [(20 * k - 1, 20 * k) for k in range(1, 6)] + [(20 * k, 20 * k - 1) for k in range(1, 6)]
ALL = [(n, n + 1) for n in range(119)] + [(n + 1, n) for n in range(119)]

def run(jobs):
    with ThreadPoolExecutor(W) as ex:
        return dict(zip(jobs, ex.map(lambda k: R.spice(re.sub(r'\W', '_', str(k)), *jobs[k]), jobs)))


def sweep():
    net = R.setp(R.netlist(), TSTEP='5u'); D = [0, .1, .2, .3, .4, .45, .5, .7, 1, 2]
    jobs = {(d, s): (pair(R.setp(net, TDC=f'{d}u'), s, dc=1.4), steps(WRAP)) for d in D for s in (None, 1, 2)}
    q = run(jobs)
    print('Steps across a 10 dB range change, +/-1.4 V on the legs. Worst of all ranges and 3 sets of parts')
    for d in D:
        for name, sel in (('quieter', WRAP[:5]), ('louder', WRAP[5:])):
            x = np.array([click(q[d, s], f'{a}>{b}') for s in (None, 1, 2) for a, b in sel])
            print(f'coarse {d:.2f} us after fine, {name:>7}: excursion {x[:, 0].max()*1e3:6.1f} mV, audio band {x[:, 1].max()*1e3:6.2f} mV')


def full():
    net = R.setp(R.netlist(), TSTEP='5u'); jobs = {}; ch = [ALL[:60], ALL[60:119], ALL[119:179], ALL[179:]]
    tdc = lambda st: R.setp(net, TDC=DOWN if st[0][0] < st[0][1] else UP)
    for lab, dc in (('signal at its peak, +/-1.4 V', 1.4), ('within 50 mV of a zero crossing', .05), ('no signal', 0)):
        for i in range(4): jobs[lab, 'shared', 1, i] = (pair(tdc(ch[i]), 1, dc=dc), steps(ch[i]))
    half = WRAP[:5] + [(n, n + 1) for n in range(0, 19, 3)]; some = [half, [(b, a) for a, b in half]]
    for lay in ('shared', 'apart'):
        for s in range(11, 19):
            for i in (0, 1): jobs['quiet spread', lay, s, i] = (pair(tdc(some[i]), s, lay, dc=0), steps(some[i]))
    m = R.setp(net, TSTEP=1)
    for n in (0, 20, 40): jobs['noise', n] = (pair(R.setp(m, N0=n), dc=0), [['x', ['noise v(diff) v1_p dec 30 20 20k'], ['onoise_total']]])
    for n in (0, 19):
        for a in (1.4, 2.1):
            jobs['thd', n, a] = (pair(R.setp(m, N0=n, N1=n), 1, sine=a).replace('.end\n', '.options reltol=1e-7 abstol=1e-14 vntol=1e-10\n.end\n'), [['t', ['tran 0.5u 6m 4m 0.5u'], ['time', 'v(diff)']]])
    q = run(jobs)
    for n in (0, 20, 40): print(f'NOISE {-n/2:6.1f} dB: {q["noise", n]["x|onoise_total"][0].real*1e6:.2f} uV rms differential, 20 Hz - 20 kHz')
    for n in (0, 19):
        for a in (1.4, 2.1):
            r = q['thd', n, a]; t, v = r['t|time'], r['t|v(diff)']; x = (t - t.mean()) / np.ptp(t); w = 2 * np.pi * 1000
            M = np.column_stack([x ** k for k in range(4)] + [f(w * h * t) for h in range(1, 11) for f in (np.sin, np.cos)])
            h = np.hypot(*np.linalg.lstsq(M, v, rcond=None)[0][4:].reshape(-1, 2).T); d = np.sqrt((h[1:] ** 2).sum()) / h[0]
            print(f'THD   {-n/2:6.1f} dB, {a} V peak per leg: {d*100:.7f} % ({R.db(d):.0f} dB), switches only')
    for lab in ('signal at its peak, +/-1.4 V', 'within 50 mV of a zero crossing', 'no signal'):
        x = {f'{a}>{b}': click(q[lab, 'shared', 1, i], f'{a}>{b}') for i in range(4) for a, b in ch[i]}
        wr = {f'{a}>{b}' for a, b in WRAP}
        for name, s in (('ordinary steps', [k for k in x if k not in wr]), ('10 dB range changes', sorted(wr))):
            v = np.array([x[k] for k in s]); i = v[:, 1].argmax()
            print(f'STEP  {lab}, {name}: audio band median {np.median(v[:, 1])*1e6:.0f} uV, worst {v[i, 1]*1e6:.0f} uV ({s[i]}, level change {v[i, 2]*1e6:.0f} uV); largest excursion {v[:, 0].max()*1e3:.2f} mV')
    for lay in ('shared', 'apart'):
        v = np.array([click(q['quiet spread', lay, s, i], f'{a}>{b}')[1] for s in range(11, 19) for i in (0, 1) for a, b in some[i]]) * 1e6
        print(f'QUIET 8 sets of parts, legs {"sharing chips" if lay == "shared" else "in separate chips"}: audio band median {np.median(v):.0f} uV, worst {v.max():.0f} uV')
    if R.LOG: print('NGSPICE MESSAGES', *sorted(R.LOG)[:10], sep='\n  ')


if __name__ == '__main__':
    sweep() if sys.argv[1:] == ['sweep'] else full()
