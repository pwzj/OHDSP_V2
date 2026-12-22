"""Fixed-point rounding-noise test behind the 36-bit number format (Design-Notes.md, section 4).

Compares textbook direct-form biquads with a trapezoidal state-variable filter (SVF).
Exact integer arithmetic; standard library only. Run: python filter_precision.py
Columns: DF1-32 = 8.24 states; DF1-dbl = 8.24 audio with 8.56 feedback states;
DF1-36 = 8.28 states; SVF-36 = 8.28 states, 2.34 coefficients; SVF36+4 = 4 extra state bits.
"""
import math, random
from concurrent.futures import ProcessPoolExecutor
def rnd(x,s): return (x+(1<<(s-1)))>>s if s>0 else x<<-s
def q(c,f): return int(round(c*(1<<f)))
def peak(f0,Q,dB,fs):
    A=10**(dB/40); w=2*math.pi*f0/fs; al=math.sin(w)/(2*Q); a0=1+al/A
    bq=((1+al*A)/a0,-2*math.cos(w)/a0,(1-al*A)/a0,-2*math.cos(w)/a0,(1-al/A)/a0)
    g=math.tan(w/2);k=1/(Q*A);a1=1/(1+g*(g+k));a2=g*a1;a3=g*a2
    return bq,(a1,a2,a3,k*(A*A-1))
def lp(f0,Q,dB,fs):
    w=2*math.pi*f0/fs;c=math.cos(w);al=math.sin(w)/(2*Q);a0=1+al
    bq=((1-c)/2/a0,(1-c)/a0,(1-c)/2/a0,-2*c/a0,(1-al)/a0)
    g=math.tan(w/2);k=1/Q;a1=1/(1+g*(g+k));return bq,(a1,g*a1,g*g*a1,None)
def df1(x,c,F,CF,SF):   # signal frac F in/out, state feedback frac SF
    b0,b1,b2,a1,a2=[q(v,CF) for v in c]; x1=x2=y1=y2=0; o=[]
    for v in x:
        acc=((b0*v+b1*x1+b2*x2)<<(SF-F))-a1*y1-a2*y2
        y=rnd(acc,CF); x2,x1,y2,y1=x1,v,y1,y; o.append(y/(1<<SF) if SF>F and F>=40 else rnd(y,SF-F)/(1<<F) if SF>F else y/(1<<F))
    return o
def svf(x,c,F,CF,SF,wide=False):
    a1,a2,a3=[q(v,CF) for v in c[:3]]; m=None if c[3] is None else q(c[3],CF-6)
    s1=s2=0;o=[]
    for v in x:
        v0=v<<(SF-F); v3=v0-s2
        # v1, v2 stay in the accumulator (full precision) until the state is stored
        A1=a1*s1+a2*v3; A2=(s2<<CF)+a2*s1+a3*v3
        s1=rnd(2*A1,CF)-s1; s2=rnd(2*A2,CF)-s2
        if m is None: y=rnd(A2,CF+SF-F)
        else: y=rnd((v0<<CF)+ ((m*rnd(A1,CF))<<6),CF+SF-F)
        o.append(y/(1<<F))
    return o
def db(e): 
    r=math.sqrt(sum(t*t for t in e)/len(e)); return 20*math.log10(r) if r else -999
def test(name,mk,args,fs,amp):
    random.seed(1); N=int(fs*1.5); bq,sv=mk(*args,fs)
    xs=[amp*(math.sin(2*math.pi*args[0]*n/fs)+math.sin(2*math.pi*997*n/fs))/2+random.uniform(-1,1)*2**-23 for n in range(N)]
    r=[]
    def run(fn,c,F,CF,SF):
        xi=[q(v,F) for v in xs]
        ref=fn([v<<(80-F) for v in xi],c_for(c,CF),80,CF,80) # near-exact, same quantised coefs
        y=fn(xi,c,F,CF,SF); h=N//2
        return db([a-b for a,b in zip(y[h:],ref[h:])])
    def c_for(c,CF): return c
    r.append(run(df1,bq,24,24,24)); r.append(run(df1,bq,24,24,56))
    r.append(run(df1,bq,28,32,28)); r.append(run(svf,sv,28,34,28)); r.append(run(svf,sv,28,34,32))
    return f"{name:34s}"+"".join(f"{v:9.1f}" for v in r)
def main():
    print("RMS error dBFS (0 dBFS=1.0)".ljust(34)+"".join(f"{t:>9s}" for t in ("DF1-32","DF1-dbl","DF1-36","SVF-36","SVF36+4")))
    jobs=[]
    with ProcessPoolExecutor(max_workers=4) as ex:
        for fs in (48000,96000,192000):
            for label,mk,args in (("peak 20Hz Q10 +6",peak,(20,10,6)),("peak 1kHz Q1 +6",peak,(1000,1,6)),
                                  ("LP 80Hz Q.707",lp,(80,.7071,0)),("LP 20Hz Q.707",lp,(20,.7071,0))):
                jobs.append(ex.submit(test,f"{label} {fs}",mk,args,fs,.25))
        for j in jobs: print(j.result(),flush=True)
    print("Pole frequency after coefficient rounding (peak, Q10, +6 dB)")
    for f0 in (10,20,80):
        for fs in (48000,192000):
            bq,sv=peak(f0,10,6,fs)
            a1,a2=[round(v*2**24)/2**24 for v in bq[3:]]
            fb=math.acos(max(-1,min(1,-a1/(2*math.sqrt(a2)))))*fs/2/math.pi
            ex=math.acos(max(-1,min(1,-bq[3]/(2*math.sqrt(bq[4])))))*fs/2/math.pi
            A1,A2,A3=[round(v*2**34)/2**34 for v in sv[:3]]
            tr=(2*A1-1)+(1-2*A3); de=(2*A1-1)*(1-2*A3)+4*A2*A2
            fv=math.acos(tr/(2*math.sqrt(de)))*fs/2/math.pi
            print(f"{f0:3d} Hz @ {fs}: exact {ex:.4f}  biquad 8.24 {fb:.4f}  SVF 2.34 {fv:.4f}")

if __name__=="__main__":
    main()
