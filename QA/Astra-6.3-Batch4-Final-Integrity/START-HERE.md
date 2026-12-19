# AR System · Astra 6.3 Batch 4 | ابدأ هنا

تصميم وتطوير منظومة AR لأحمد ربيع. هذه مراجعة تطوير معزولة. لا توجد موافقة إنتاج، ولا ينبغي توصيل الملف بأي شيت فعلي.

1. اقرأ [التقرير والقرارات الهندسية](Report.md) ثم [تقييم الإغلاق](Closure.md).
2. افحص [مصدر البناء](identity.json) و[التغييرات](changes.patch) و[GitHub Actions](https://github.com/MahmoudRabee/ar-system/actions/runs/50551490980).
3. ابدأ من [تجارب التزامن](evidence/integrity4.json)، خصوصًا late-edit وmanual-after-read وresolve-stale. قارن [نتيجة التوقع السابق](evidence/old32.json) مع [النتيجة الحالية](evidence/p0.json). راجع [حالات الاستيراد](evidence/legacy4.json) و[النقل](evidence/wire.json).
4. راجع أدوات التحقق قبل التنفيذ. الحزمة المستقلة [Muse-Batch4.zip](Muse-Batch4.zip) و[بصمتها](Muse-Batch4.zip.sha256) في مجلد GitHub. لا تتضمن App1 أو ملفات أطفال أو نسخ قواعد بيانات. مجلد source يضم الملفات المتغيرة فقط. تحتاج مراجعة البناء إلى Git لأنه يحتوي مرجع App1.

## الهوية

- الفرع `dev/astra-6.3-batch4-final-integrity`
- [الأب](https://github.com/MahmoudRabee/ar-system/commit/2507095a869a3b3f6728bcc4cf5422f271726bb3)
- [الكود المختبر](https://github.com/MahmoudRabee/ar-system/commit/b544c8b52fee67af0dd8575311a4275dcb9cafd1)
- التزام التسليم هو الابن المباشر للكود المختبر على الفرع ويضيف هذا المجلد فقط. لا يمكن إدراج بصمة Git النهائية في نفس الالتزام الذي تحدد بصمته. الرقم الكامل مثبت في رسالة التسليم ويطبعه أمر التحقق أدناه. قارنه بالقيمة المستقلة قبل الاعتماد. لا تفترض ثبات رأس الفرع.

## التحقق المستقل

في مجلد نظيف على PowerShell، قارن البصمة يدويًا أيضًا بالقيمة التي استلمتها خارج GitHub. أول تحقق يعمل دون شبكة. الثاني يراجع تاريخ Git ويعيد بناء التطبيقين التجريبي والمتصل في مجلد مؤقت ويتحقق من ملفات التسليم.

```powershell
Get-FileHash Muse-Batch4.zip -Algorithm SHA256
Expand-Archive Muse-Batch4.zip -DestinationPath kit
python -B kit/verify.py
git clone --single-branch --branch dev/astra-6.3-batch4-final-integrity https://github.com/MahmoudRabee/ar-system.git ar-check
$delivery=git -C ar-check rev-parse HEAD
python -B kit/verify.py --repo ar-check --delivery $delivery
```

## تشغيل الاختبارات

استخدم Python 3.12 وNode 22 وChrome ومجلدات متصفح مؤقتة وبيئة Python منفصلة. الاختبارات تستخدم محاكيًا محليًا فقط. لا تضف أي ملفات إلى kit ولا تنشر ملفات النتائج المؤقتة. راجع رمز الخروج لكل أمر. release اسم قناة البناء داخل المعمل.

```powershell
Set-Location ar-check
git switch --detach b544c8b52fee67af0dd8575311a4275dcb9cafd1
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
node ../kit/test_protocol4.js
python -B tests/test_integrity4.py $app cas.json
python -B tests/test_legacy4.py $app legacy.json
python -B tests/test_legacy_wire4.py $app wire.json
python -B tests/test_recovery4.py $app archive.json
python -B tests/test_batch3.py $app p0.json
python -B tests/test_delete_ack.py $app
python -B tests/test_delete_reconcile.py $app
python -B tests/test_two_tabs.py $app
python -B tests/test_batch2_recovery.py $app recovery.json
python -B tests/test_trash_ui.py $app
python -B ../kit/test_snapshot4.py $app
python -B tests/run_c31_local.py
```

تأكد أن gas.json يعرض 12 نجاحًا من 12. مجموعات G المحلية شُغلت بالتوازي عبر AR_LAB_SLOT من 5 إلى 8 في مجموعات 01–05 و06–10 و11–15 و16–21. أمر التشغيل الكامل أعلاه متتابع. للمقارنة مع التوقعات الأصلية شغّل الآتي من نفس مجلد الكود. يتوقع فشل كل أمر اختبار في حالة واحدة موثقة.

```powershell
git worktree add --detach ../prior 2507095a869a3b3f6728bcc4cf5422f271726bb3
python -B ../prior/tests/test_batch3.py $app old32.json
python -B ../prior/tests/test_delete_reconcile.py $app
```
