import sys,json,math,collections
b=json.load(open(sys.argv[1])); z=[0,.155,.62,.83,1.29,1.45]; L=collections.Counter(); V=collections.Counter(); ly=collections.defaultdict(collections.Counter); wd=collections.defaultdict(collections.Counter)
for t in b['tracks']: d=math.dist(t[3:5],t[5:7]); L[t[0]]+=d; ly[t[0]][t[1]]+=d; wd[t[0]][round(t[2],2)]+=d
for v in b['vias']: V[v[0]]+=1
G={'RGMII TX':['ETH1_GTX_CLK','ETH1_TX_CTL']+['ETH1_TXD%d'%i for i in range(4)],'RGMII RX':['ETH1_RX_CLK','ETH1_RX_CTL']+['ETH1_RXD%d'%i for i in range(4)],'eMMC':['SDMMC2_CK','SDMMC2_CMD']+['SDMMC2_D%d'%i for i in range(8)],'SD':['SDMMC1_CK','/Storage/SD_CLK','SDMMC1_CMD']+['SDMMC1_D%d'%i for i in range(4)]}
G['RGMII TX PHY side']=[n for n in L if n.startswith('Net-(U801-TX')]; G['RGMII RX PHY side']=[n for n in L if n.startswith('Net-(U801-RX')]
G['pairs']=[n for n in L if any(k in n for k in('MDI','USBH_D','USB3DR_D','PCIE_RX','PCIE_TX','COMBOPHY_TX1','REFCLK','CLK0','CLKOUT','CLKIN'))]
for g,ns in G.items(): print(g,', '.join('%s %.1f(%dv)'%(n.split('/')[-1],L[n],V[n]) for n in sorted(ns) if n in L))
c=collections.Counter()
for n in L:
    k=b['cls'].get(n,'').split(',')[0]
    if 'SE_50' in k:
        for w,d in wd[n].items(): c['0.15 mm' if w>=.145 else 'thinner']+=d
print('SE_50R width share',dict(c)); print('total track %.1f m, vias %d'%(sum(L.values())/1000,sum(V.values())))
