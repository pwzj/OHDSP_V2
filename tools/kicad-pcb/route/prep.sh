S=${WORK:?set WORK to a work folder}; K="/c/Program Files/KiCad/10.0/bin"; P=OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/Streamer-STM32MP257F
[ -f $S/rt/ddr.kicad_pcb ] || git show 030c982:$P.kicad_pcb > $S/rt/ddr.kicad_pcb
"$K/python.exe" $S/rt/tweak.py $S/rt/ddr.kicad_pcb $S/rt/t${2:-0}.kicad_pcb $S/rt/${1:-mv}.json 2>&1 | grep -v Debug; git show HEAD:$P.kicad_pro > $S/rt/t${2:-0}.kicad_pro
("$K/kicad-cli.exe" pcb drc --severity-all --format json -o $S/rt/d${2:-0}.json $S/rt/t${2:-0}.kicad_pcb >/dev/null; python $S/rt/drc.py $S/rt/d${2:-0}.json | grep -v "J1002\|lib_\|via_d\|nonm\|unconn\|silk.*|\|parity" | cut -c1-230) &
"$K/python.exe" $S/rt/dump.py $S/rt/t${2:-0}.kicad_pcb $S/rt/b${2:-}.json 2>&1 | grep -v Debug; wait
