import sys,json,collections
import os; S=os.path.dirname(os.path.abspath(__file__))+'/'
sys.path.insert(0,S)
from sx import *
t=loads(open(S+'pwr.net',encoding='utf8').read())[0]
exp=json.load(open(S+sys.argv[1]))
actual={}; names=collections.Counter()
for n in walk(t,'net'):
    full=kid(n,'name')[1]; nm=full.split('/')[-1]; names[nm]+=1
    for nd in kids(n,'node'):
        actual[f"{kid(nd,'ref')[1]}.{kid(nd,'pin')[1]}"]=full
# group expected by net -> must all land in one actual net, and different expected nets in different actual nets
grp=collections.defaultdict(set)
for k,v in exp.items():
    if v!='NC': grp[v].add(actual.get(k))
split={k:v for k,v in grp.items() if len(v)!=1}
owner=collections.defaultdict(set)
for k,v in grp.items():
    for a in v: owner[a].add(k)
merged={a:v for a,v in owner.items() if len(v)>1}
print('expected nets',len(grp),'split',split,'merged',merged,'dup names',[n for n,c in names.items() if c>1])
