# AR System · Astra 6.3 Batch 3 P0

مراجعة مستقلة لسلامة الحذف والاسترداد. تصميم وتطوير منظومة AR لأحمد ربيع. هذه نسخة تطوير معملية فقط.

ابدأ من [التقرير الهندسي](Report.md) ثم قارن [Batch 2](evidence/baseline.json) و[Batch 3](evidence/candidate.json) خصوصًا unlink وlate-edit. اقرأ [نتيجة الاسترداد الفعلي داخل المعمل](evidence/snapshot.log) و[إثبات هوية البناء](identity.json). شغّل التحقق بعد مراجعة السكربتات.

- [كود الاختبار الثابت](https://github.com/MahmoudRabee/ar-system/commit/8ad7a50bc2a574f07cd688ef1a175fe6cf2931f6)
- [GitHub Actions](https://github.com/MahmoudRabee/ar-system/actions/runs/50543677355)
- [الحزمة](Muse-P0.zip) و[بصمتها](Muse-P0.zip.sha256) في مجلد GitHub خارج الأرشيف. النسخة المفكوكة تشمل المصدر المتغير وملف changes.patch والأدلة. المجلد source للمقارنة فقط.
- [الفهرس](SHA256SUMS) يسجل SHA-256 لكل ملف داخلي ما عدا الفهرس نفسه. بصمة ZIP تشمل الفهرس. قارنها أيضًا بالقيمة المرسلة عبر قناة مستقلة.

## التحقق

PowerShell في مجلد تنزيل فارغ. التحقق الأول مستقل دون شبكة أو Google. التحقق الإضافي يتطلب نسخة Git مع Node وPython ويعيد بناء HTML من ملفات الالتزام في مجلد مؤقت. استُبعد App1 والبيانات التاريخية من ZIP. لا تضع ملفات إضافية في مجلد المراجعة.

```powershell
Get-FileHash Muse-P0.zip -Algorithm SHA256
Expand-Archive Muse-P0.zip -DestinationPath kit
python -B kit/verify.py
python -B kit/preflight.py
git clone --single-branch --branch dev/astra-6.3-batch3-p0 https://github.com/MahmoudRabee/ar-system.git ar-lab
python -B kit/verify.py --repo ar-lab
```

## إعادة التشغيل

استخدم حساب نظام تجريبيًا ومجلدًا جديدًا وChrome وPython 3.12 وNode 22. نزّل مكتبة Playwright في بيئة Python مخصصة. ملفا HTML لهما قناتان مختلفتان. release هنا تسمية تقنية للبناء القادر على الاتصال داخل المعمل. لا تفتح ملفات بيانات من الجهاز الحقيقي. الأوامر تترك سجل المحاكي محليًا. لا تدفع نتائجه الخام.

```powershell
Set-Location ar-lab
git switch --detach 8ad7a50bc2a574f07cd688ef1a175fe6cf2931f6
python -m pip install playwright==1.55.0
python -B tests/test_source_pin.py
python -B tests/test_qa_export.py
$env:AR_CHANNEL='trial'
python -B App2/source/build.py
New-Item -ItemType Directory site
Copy-Item App2/source/dist-trial/*TRIAL.html site/index.html
python -B tests/check_trial.py
python -B tests/test_batch2_boundaries.py site/index.html
$env:AR_CHANNEL='release'
python -B App2/source/build.py
$app='App2/source/dist/AR-Session-Tracker.html'
Get-FileHash $app,site/index.html,App3/apps-script-c3/Code.gs
node tests/c3/test_gas_c3.js App3/apps-script-c3 gas.json
node ../kit/test_protocol.js
python -B tests/test_batch3.py $app candidate.json
python -B tests/test_trash_ui.py $app
python -B ../kit/test_recover_snapshot.py $app
python -B tests/test_delete_ack.py $app
python -B tests/test_delete_reconcile.py $app
python -B tests/test_two_tabs.py $app
python -B tests/test_batch2_recovery.py $app recovery.json
python -B tests/run_c31_local.py
```

افحص مخرجات كل خطوة ورمز الخروج وشرط passed=total=12 في gas.json. اختبارات G في الدليل المحلي شغّلت مجموعات 01–05 و06–10 و11–15 و16–21 عبر AR_LAB_SLOT من 5 إلى 8. الأمر الأخير أعلاه يشغّلها بالتتابع كما في CI.

لإعادة المقارنة استخدم مجلدًا مستقلاً للدفعة السابقة. فشل الأمرين الأخيرين متوقع عند إعادة إنتاج العيوب والعقد القديم.

```powershell
$lab=(Get-Location).Path
git worktree add --detach ../prior df67a90a3391806d929851d7e17d7cc4a94e5cc9
Set-Location ../prior
$env:AR_CHANNEL='release'
python -B App2/source/build.py
python -B "$lab/tests/test_batch3.py" App2/source/dist/AR-Session-Tracker.html baseline.json
python -B tests/test_delete_ack.py "$lab/App2/source/dist/AR-Session-Tracker.html" offline-only
```

التحقق يثبت اتساق الملفات والنتائج المسجلة وليس توقيعًا لهوية منفذ التجربة. اختبارات الاسترداد والبروتوكول الإضافية في الحزمة نُفذت محليًا بعد تثبيت الكود. لم تتغير ملفات التطبيق بعدها. للتدقيق في الفصل بين المصدر والتسليم شغّل من نسخة Git عند رأس التسليم `git diff --name-only 8ad7a50 HEAD` وتأكد أن كل المسارات تحت QA/Astra-6.3-Batch3-P0.
