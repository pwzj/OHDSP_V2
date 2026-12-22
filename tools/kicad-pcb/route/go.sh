# usage: go.sh TAG BT UT iters-time finish-time var ; env passes solver settings
S=${WORK:?set WORK to a work folder}
T=$1; mkdir -p $S/rt/r$T; cp $S/rt/s2.py $S/rt/r$T/s2run.py; cp $S/rt/router.exe $S/rt/r$T/router.exe
sed "s#{S}/rt/router.exe#{S}/rt/r$T/router.exe#" $S/rt/lib.py > $S/rt/r$T/lib.py
sed -i "s#sys.path.insert(0,S+'/rt')#sys.path[:0]=[S+'/rt/r$T']#; s#VAR+os.environ.get('BT','')#VAR+os.environ.get('BT','')+'$T'#" $S/rt/r$T/s2run.py
BT=$2 UT=$3 DUMP=$S/rt/dump$T.txt $S/v/Scripts/python $S/rt/r$T/s2run.py $S 400 $4 $5 $6 > $S/rt/log$T.txt 2>&1
echo "== $T"; grep -E "^it|dropped|finish|AUDIT|best|FAIL|Error" $S/rt/log$T.txt | cut -c1-110 | tail -4; grep "no path" $S/rt/log$T.txt | cut -c1-900; grep "^failed nets" $S/rt/log$T.txt | cut -c1-1600; grep "^failed [fr]a" $S/rt/log$T.txt | cut -c1-1500
