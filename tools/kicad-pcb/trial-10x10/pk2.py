import json,sys,subprocess,concurrent.futures as cf,os
S=sys.argv[1]; o=json.load(open(S+'/sm/cy.json')); G=json.load(open(S+'/sm/grp.json'))
F={r:[v[0]-70,v[1]-50,v[2]-70,v[3]-50] for r,v in o.items()}
def trio():
    L=[]; loose=0
    for side,s in(('F',0),('B',1)):
        g=[[0]*200 for _ in range(140)]     # 0.5 mm grid, origin x30 y5
        for r,k in G.items():
            if k!='trio' or o[r][4]!=side: continue
            b=F[r]; cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2
            if not(34.9<cx<92 and 11<cy<66.5): loose+=(b[2]-b[0])*(b[3]-b[1]); continue
            for y in range(int((b[1]-5)*2),int((b[3]-5)*2)+1):
                for x in range(int((b[0]-30)*2),int((b[2]-30)*2)+1): g[y][x]=1
        for y in range(int((11-5)*2),int((50.5-5)*2)):
            for x in range(int((63-30)*2),int((87.3-30)*2)): g[y][x]=1      # DDR4 tracks
        # close 2 mm gaps
        for a in range(2):
            for y in range(140):
                xs=[x for x in range(200) if g[y][x]]
                for p,q in zip(xs,xs[1:]):
                    if q-p<=5:
                        for x in range(p,q): g[y][x]=1
        for y in range(140):
            x=0
            while x<200:
                if g[y][x]:
                    e=x
                    while e<200 and g[y][e]: e+=1
                    L.append([30+x/2,5+y/2,(e-x)/2,.5,s]); x=e
                else: x+=1
    M=[]                                  # merge equal rows
    for t in L:
        for m in M:
            if m[0]==t[0] and m[2]==t[2] and m[4]==t[4] and abs(m[1]+m[3]-t[1])<1e-6: m[3]+=.5; break
        else: M.append(t)
    return M,loose
# name w h side(0 F,1 B,2 through both,3 either) edge(0 free,1 right,2 any) pull to MPU
def blocks(v):
    e=3 if 'r' in v['opt'] else 0; q=[('J801',19,17.6,2,1,0),('J1001',19.3,8.7,2,1,0),('J1002',12,10.7,2,1,0),('U903',11.7,12.2,2,1,0),
     ('phy',22,20,0,0,.3),('b1',16.8,11,e,0,0),('b2',15.4,11,e,0,0),('bk5',14.1,12,e,0,0),('inp',17,13,0,0,0),('usbp',12.8,8.6,e,0,0),('clk',15,10,e,0,0),('m2x',10,8,0,0,.2),
     ('J601',15.8,18,1 if 'd' in v['opt'] else 0,2,0),('J101',10.2,10.1,2,2,0),('J102',10.2,10.1,2,2,0) ,('JP101',7.5,4,2,0,0),
     ('J1101',50.7,7 if 'p' not in v['opt'] else 5,2,0,0),('SW501',12.6,13.1,2,0,0),('J501',7.5,8.7,0,0,0),('J502',7.5,3.7,2,0,0),('J401',5,2.4,2,0,0),
     ('SW101',6.2,12,0,0,0),('SW502',6.2,10.5,0,0,0),('SW1001',6.2,12,0,0,0),('M2',38,22.6,1,0,.3)]
    ed=0 if 'i' in v['opt'] else 2
    q+=[('SPI%d'%i,23,8.6,2,ed,0) for i in range(v['spi'])]+[('I2C%d'%i,18.2,8.5,2,ed,0) for i in range(v['i2c'])]+[('I2S%d'%i,*((28,8.6) if 'b' in v['opt'] else (20.4,6)),2,ed,0) for i in range(v['i2s'])]
    return [t for t in q if t[0] not in v.get('no',())]
if __name__=='__main__':
    T,l=trio(); print('fixed rects',len(T),'area F %.0f B %.0f'%tuple(sum(t[2]*t[3] for t in T if t[4]==s) for s in(0,1)),'loose parts mm2 %.0f'%l)
    V=json.loads(sys.argv[2]); N=sys.argv[3]; gap=sys.argv[4]; seeds=int(sys.argv[5]); J=[]
    for i,v in enumerate(V):
        f=f'{S}/sm/w{i}.txt'; q=blocks(v); open(f,'w').write('W 100 100\n'+''.join('T %g %g %g %g %d\n'%tuple(t) for t in T)+''.join('B %s %g %g %d %d %g\n'%t for t in q)); J+=[(i,f,s) for s in range(seeds)]
    run=lambda j:(j[0],j[2],subprocess.run([S+'/sm/pk2.exe',j[1],str(j[2]+1),N,gap],capture_output=True,text=True).stdout)
    with cf.ThreadPoolExecutor(14) as ex: R=list(ex.map(run,J))
    for i,v in enumerate(V):
        r=sorted((float(t.split()[1]),float(t.split()[2]),s,t) for k,s,t in R if k==i); print(v,'overlap',[round(x[0],1) for x in r[:5]]); open(f'{S}/sm/near{i}.txt','w').write(r[0][3])
