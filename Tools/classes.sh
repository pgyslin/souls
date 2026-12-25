#!/bin/bash
# Fights a boss with every class, four at a time, without rendering. Usage: classes.sh boss level seconds [extra options]
cd "$(dirname "$0")/.."; B=$1; LV=$2; T=$3; shift 3; n=0
for c in ${CLASSES:-Chevalier Guerrier Voleur Pisteur Sorcier Clerc Gunslinger TisseFaille ForgeAme Moissonneur Chronarque}; do
  VIEW=0 LIMIT=$((T+60)) TAG=cls_$c bash Tools/play.sh "-SutureMap=ValCousu -SutureBotBoss=$B -SutureBotLevel=$LV -SutureClass=$c -SutureBotTime=$T $*" > Saved/cls_$c.txt 2>&1 &
  n=$((n+1)); sleep 2; ((n%${PAR:-4}==0)) && wait
done; wait
python - ${CLASSES:-Chevalier Guerrier Voleur Pisteur Sorcier Clerc Gunslinger TisseFaille ForgeAme Moissonneur Chronarque} <<'P'
import re,sys
for c in sys.argv[1:]:
    t=open(f"Saved/TestLogs/cls_{c}_0.log",encoding="utf8",errors="replace").read(); r=re.search(r"\[RESULT\] won=(\d).*?time=(\d+) deaths=(\d+).*?attacks=(.*)",t); pts=[(int(a),float(h)) for a,h in re.findall(r"\[BOT\] t=(\d+) .*?boss=\w+ (\d+)/\d+ ",t)]
    loss=sum(max(0,a[1]-b[1]) for a,b in zip(pts,pts[1:])); span=sum(b[0]-a[0] for a,b in zip(pts,pts[1:]) if b[1]<=a[1]); print(f"{c:12} won={r and r[1]} time={r and r[2]} deaths={r and r[3]} dps={loss/max(span,1):.0f} attacks={len(r[4].split(',')) if r else 0} errors={len(re.findall('LogSuture: Error|Fatal|Ensure',t))}")
P
