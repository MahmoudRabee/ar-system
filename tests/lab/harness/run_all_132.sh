#!/bin/bash
# تشغيل كل اختبارات 1.3.0 بالترتيب على نفس البناء — بيانات وهمية بس
cd /home/claude/lab132/harness
OUT=/home/claude/lab132/out
{
echo "build index.html sha256: $(sha256sum /home/claude/lab132/site/app2/index.html | cut -c1-64)"
echo "build dist sha256:       $(sha256sum /home/claude/dev132/App2-AR-Session-Tracker/source/dist/index.html | cut -c1-64)"
echo "1.2.0 (app2old) sha256:   $(sha256sum /home/claude/lab132/site/app2old/index.html | cut -c1-64)"
echo "started $(date '+%Y-%m-%d %H:%M:%S %z')"
} > $OUT/run-130-all.log
for t in ${SUITES:-t130_gate t130_new t130_master t130_compat t130_imp t130_12 t130_extra t130_more t130_alias t130_review}; do
  s=$(date +%s); timeout 2400 python3 $t.py > $OUT/run-$t.log 2>&1; rc=$?
  echo "$t exit=$rc seconds=$(( $(date +%s) - s ))" >> $OUT/run-130-all.log
done
echo "finished $(date '+%Y-%m-%d %H:%M:%S %z')" >> $OUT/run-130-all.log
