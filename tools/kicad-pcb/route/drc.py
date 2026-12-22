import json,sys,collections
d=json.load(open(sys.argv[1]))
for k in('violations','schematic_parity','unconnected_items'):
    v=d.get(k,[]); print(k,len(v),collections.Counter((x['type'],x['severity']) for x in v).most_common())
seen=collections.Counter()
for k in('violations','schematic_parity'):
    for x in d[k]:
        if x['type'] in('silk_overlap','silk_over_copper','lib_footprint_mismatch','silk_edge_clearance','text_height','text_thickness'): continue
        seen[x['type']]+=1
        if seen[x['type']]<=7: print(x['type'],x['description'][:140],'|',' ; '.join(i['description'][:70]+' @%.1f,%.1f'%(i['pos']['x']-70,i['pos']['y']-50) for i in x['items'][:2]))
