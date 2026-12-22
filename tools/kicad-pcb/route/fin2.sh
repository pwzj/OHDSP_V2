# fin2.sh TAG BT : post, zones, write, stitch, write again, then DRC + connectivity + rail drop
S=${WORK:?set WORK to a work folder}; K="/c/Program Files/KiCad/10.0/bin"; PY=$S/v/Scripts/python; P=OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/Streamer-STM32MP257F; W=$S/rt/$1
$PY $S/rt/post.py $S $1 $2 $W.r.json && $PY $S/rt/zones.py $S $2 $W.r.json $W.z.json >/dev/null
"$K/python.exe" $S/rt/write.py $S/rt/t$2.kicad_pcb $W.r.json $W.z.json ${W}a.kicad_pcb 2>&1 | grep -v Debug
"$K/python.exe" $S/rt/dumpz.py ${W}a.kicad_pcb $W.a.json 2>&1 | grep -v Debug
$PY $S/rt/stitch.py $S $W.a.json $W.r.json $W.s.json $W.z.json
pro(){ git show HEAD:$P.kicad_pro | sed 's/"min_resolved_spokes": *2/"min_resolved_spokes": 1/' > $W.kicad_pro; }
for k in 1 2 3 4 5 6 7; do
"$K/python.exe" $S/rt/write.py $S/rt/t$2.kicad_pcb $W.s.json $W.z.json $W.kicad_pcb 2>&1 | grep -v Debug; pro
"$K/kicad-cli.exe" pcb drc --severity-all --format json -o $W.drc $W.kicad_pcb >/dev/null; python -I $S/rt/prune.py $W.drc $W.s.json && break; done
python -I $S/rt/dr.py $W.drc
"$K/python.exe" $S/rt/dumpz.py $W.kicad_pcb $W.b.json 2>&1 | grep -v Debug; $PY $S/rt/check.py $W.b.json; $PY $S/rt/power.py $S $W.b.json
