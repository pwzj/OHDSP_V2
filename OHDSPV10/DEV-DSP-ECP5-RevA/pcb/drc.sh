# drc.sh board.kicad_pcb : design rule check against the project's rules, summary only
H=$(cd "$(dirname "$0")" && pwd -W); b=${1%.kicad_pcb}
if [ "$(basename $b)" != DSP-ECP5-RevA ]; then     # a trial board: give it the project's rules and libraries
  cp $H/../KiCad-Project/DSP-ECP5-RevA.kicad_pro $b.kicad_pro; python $H/rules.py $b.kicad_pro
  sed 's#${KIPRJMOD}/../../..#'"$(cd $H/../../.. && pwd -W)"'#' $H/../KiCad-Project/fp-lib-table > $(dirname $b)/fp-lib-table
fi
"/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" pcb drc --severity-all --units mm --format json -o $b-drc.json $1 >/dev/null
python - $b-drc.json <<'P'
import json,sys,collections
j=json.load(open(sys.argv[1])); c=collections.defaultdict(list)
for v in j['violations']+j['unconnected_items']: c[v['severity'],v['type']].append(' | '.join(f"{i['description'][:70]} @{i['pos']['x']-50:.1f},{i['pos']['y']-50:.1f}" for i in v['items']))
for (s,t),l in sorted(c.items(),key=lambda q:(q[0][0],-len(q[1]))):
    print(s,t,len(l)); [print('    ',x) for x in l[:5 if s=='error' or t=='unconnected_items' else 2]]
P
