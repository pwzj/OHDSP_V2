# trial.sh work-folder seconds : route the placed board with three router settings at once, then check each
H=$(cd "$(dirname "$0")" && pwd -W); W=$1; K="/c/Program Files/KiCad/10.0/bin/python.exe"
run(){ d=$W/v$1; mkdir -p $d; cp $W/router.exe $d/; shift; env NT=4 "$@" "$K" $H/route.py $W/a.kicad_pcb $d/r.kicad_pcb $d $T 2>&1 | grep -E 'OPEN|tracks|width|Error|line' > $d/sum.txt; sh $H/drc.sh $d/r.kicad_pcb > $d/drc.txt 2>&1; }
T=$2; run 1 P0=.6 & run 2 P0=.3 PG=1.15 HI=.3 & run 3 P0=.3 PG=1.2 HI=.3 & wait
for v in 1 2 3; do echo "== $v"; cut -c1-300 $W/v$v/sum.txt; grep -vE '^ ' $W/v$v/drc.txt | paste -sd';'; done
