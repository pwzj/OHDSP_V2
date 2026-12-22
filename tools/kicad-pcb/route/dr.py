import json,sys,collections
d=json.load(open(sys.argv[1])); print(dict(collections.Counter(v['type'] for v in d['violations']))); print('unconnected',len(d['unconnected_items'])); c=collections.Counter()
for v in d['violations']:
    if v['type'] not in('lib_footprint_issues','silk_overlap','silk_over_copper','silk_edge_clearance','nonmirrored_text_on_back_layer','isolated_copper') and c[v['type']]<int(sys.argv[2] if len(sys.argv)>2 else 5): c[v['type']]+=1; print(v['type'],v['severity'],v['description'][-60:],' ; '.join(i['description'][:75]+' @%.2f,%.2f'%(i['pos']['x'],i['pos']['y']) for i in v['items']))
