# trial.sh work-folder seconds : place, route with four router settings at once, then check each (work folder holds router.exe)
H=$(cd "$(dirname "$0")" && pwd -W); W=$1; T=$2; K="/c/Program Files/KiCad/10.0/bin/python.exe"
"$K" $H/place.py $W/a.kicad_pcb | grep -E 'CLASH|UNPLACED|placed'
run(){ d=$W/v$1; mkdir -p $d; cp $W/router.exe $d/; shift; env NT=4 "$@" "$K" $H/route.py $W/a.kicad_pcb $d/r.kicad_pcb $d $T > $d/sum.txt 2>&1; sh $H/drc.sh $d/r.kicad_pcb > $d/drc.txt 2>&1; }
run 1 P0=.6 & run 2 P0=.3 PG=1.15 HI=.3 & run 3 P0=.3 PG=1.2 HI=.3 & run 4 P0=.6 PG=1.2 HI=1 & wait
for v in 1 2 3 4; do echo "== $v"; grep -E 'OPEN|tracks|Error|line' $W/v$v/sum.txt | cut -c1-300; grep -vE '^ ' $W/v$v/drc.txt | paste -sd';'; done
