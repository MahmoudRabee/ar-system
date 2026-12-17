#!/bin/bash
# جولة النسخة المرشحة 1.3.2: الـ10 مجموعات + اختبارات القبول الجديدة — بيانات وهمية بس
cd /home/claude/lab132/harness
bash run_all_132.sh
s=$(date +%s); timeout 2400 python3 t132_accept.py > /home/claude/lab132/out/run-t132_accept.log 2>&1; rc=$?
echo "t132_accept exit=$rc seconds=$(( $(date +%s) - s ))" >> /home/claude/lab132/out/run-130-all.log
echo "ALL DONE $(date '+%H:%M:%S')" >> /home/claude/lab132/out/run-130-all.log
