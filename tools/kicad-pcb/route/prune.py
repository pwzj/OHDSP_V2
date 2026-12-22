import sys,json,math
d=json.load(open(sys.argv[1])); R=json.load(open(sys.argv[2])); n=0
for v in d['violations']:
    if v['type'] in('via_dangling','track_dangling'):
        i=v['items'][0]; x,y=i['pos']['x'],i['pos']['y']; net=i['description'].split('[')[1].split(']')[0]
        if v['type']=='via_dangling':
            q=[a for a in R['vias'] if math.dist(a[1:3],(x,y))<.02 and a[0]==net]
            for a in q: R['vias'].remove(a); n+=1
        else:
            q=[t for t in R['tracks'] if t[0].replace('{slash}','/')==net.replace('{slash}','/') and min(math.dist(t[3:5],(x,y)),math.dist(t[5:7],(x,y)))<.02 and math.dist(t[3:5],t[5:7])<1.2]
            q=[t for t in q if ['F.Cu','In1','In2','In3','In4','B.Cu'][t[1]] in i['description']][:1]
            for t in q: R['tracks'].remove(t); n+=1
print('pruned',n); json.dump(R,open(sys.argv[2],'w')); sys.exit(0 if n==0 else 1)
