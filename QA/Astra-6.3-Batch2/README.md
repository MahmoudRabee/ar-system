# AR System • Astra 6.3 Batch 2 | Muse

[التقرير وقرارات المالك](Report.md) · [بيان البصمات](identity.json) · [حزمة المراجعة](Muse-Batch2.zip) · [بصمة الحزمة](Muse-Batch2.zip.sha256)

**للمراجعة فقط**. اختبارات محلية ببيانات وهمية، لا نشر. لم يتغير App1. المصدر [0f1fc9d](https://github.com/MahmoudRabee/ar-system/commit/0f1fc9d7f4cfcbe3ac0dd7b777e746b8a5f922bb) مبني على [b462807](https://github.com/MahmoudRabee/ar-system/commit/b4628070944c23e509938a797b18f39ef0b5d5b6). لا تعتمد على Pages لتجربة هذه الشفرة.

## تحقق مستقل

نزّل الأرشيف وملف البصمة من الالتزام نفسه. قارن SHA-256 مع القيمة التي أرسلها المالك بقناة مستقلة. في PowerShell من مجلد التنزيل الجديد استخدم الأوامر التالية.

```powershell
Get-FileHash Muse-Batch2.zip -Algorithm SHA256
Expand-Archive Muse-Batch2.zip -DestinationPath MuseCheck
python -B MuseCheck/verify.py
git clone --single-branch --branch dev/astra-6.3-batch2 https://github.com/MahmoudRabee/ar-system.git ar-check
python -B MuseCheck/verify.py --repo ar-check
```

التحقق الأول مستقل دون شبكة. الثاني يقارن مع Git ويعيد بناء الملفين مؤقتًا باستخدام App1 المثبت من المستودع. راجع البرنامج قبل تنفيذه. البصمات تقيس سلامة المحتوى ولا تثبت وحدها أن المشغل أمين. تُحفظ داخل الأرشيف ملفات source المختارة وchanges.patch وevidence وverify.py وفهرس SHA256SUMS. لا تطبق الفرق على الالتزام المختبر. النسخة الكاملة من معمل الاختبارات تأتي من Git. لا تضع مخرجاتك داخل مجلد التحقق.

## إعادة التشغيل المحلية

داخل clone منفصل مع Git وPython 3.12 وNode 22 وChrome وPlaywright. استخدم بيئة افتراضية ومجلدًا جديدًا. لا ترفع أي سجل أو مجلد مؤقت. أوامر PowerShell التالية تعيد بناء القناتين ثم تجري الاختبارات. يلزم أن تنتهي كل خطوة بنجاح وأن يتساوى passed وtotal في gas.json مع 12.

```powershell
Set-Location ar-check
git switch --detach 0f1fc9d7f4cfcbe3ac0dd7b777e746b8a5f922bb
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
python -B tests/test_delete_ack.py $app
python -B tests/test_delete_reconcile.py $app
python -B tests/test_two_tabs.py $app
python -B tests/test_batch2_recovery.py $app recovery.json
python -B tests/run_c31_local.py
```

نتائج G المرفقة استُخرجت من أربع تشغيلات G01–05 و06–10 و11–15 و16–21 باستخدام AR_LAB_SLOT من 1 إلى 4. التشغيل الكامل أعلاه ينفذها بالتتابع. اختبارات mock تعزل الشبكة عن Google. لا تستخدم observe_sync.py وحده كاختبار قبول، فهو تشخيص تاريخي للواجهة السابقة.

## بروتوكول جهازين بعد مراجعة Muse

1. ابدأ بملفَّي متصفح فارغين ومختلفين، حسابين تجريبيين ووجهة جديدة فارغة تمامًا. ثبّت بصمات العميل والسكربت وافحص وجود deleteDigest وdeleteSeal في مخطط الجلسات. استخدم App3/apps-script-c3 فقط بعد إذن إعداد بيئة تجريبية معزولة. لا توصل أي ملف من الإنتاج. Trial لا يزامن. يلزم بناء الاتصال من الالتزام المحدد على أصل HTTPS منفصل محكوم. لا تضف رموز الربط أو عناوين الخدمة إلى المستودع.
2. استخدم LAB-A وLAB-B ومعرف جلسة جديد لكل سيناريو. احتفظ محليًا بسجل قبل وبعد لكل خطوة يشمل معرّفًا وهميًا، عدد الصفوف، rev وupdatedAt وحالة الصفين المحلي والبعيد، عدد النسخ النشطة، وجود الختم ونتيجة التراجع. لا تسجل مفاتيح أو روابط أو أسماء. احتفظ بنسخة خارجية قابلة للاستعادة على ملف معزول قبل بدء كل سيناريو.
3. ابدأ بجلسة واحدة، أرسلها من A وتحقق بصريًا من صف نشط واحد، ثم احذفها وتحقق من صف واحد محذوف وختم صالح قبل الإفراغ. قارن التواريخ وتنسيق الأعمدة والقيم الفارغة. توقف إذا تغيّر تمثيل الصف ومنع التحقق.
4. كرر مع فقد الرد بعد إثبات الكتابة على الشيت التجريبي، ثم إرسال الآن وإعادة تحقق. افصل الربط وبدّل إلى وجهة معمل ثانية فارغة ثم عد للأصل. يجب ألا يصل حذف للوجهة الثانية. جرّب دون اتصال ثم التراجع. راقب حالة السلة وسجل العمليات.
5. جهّز المعرف نفسه على B من نسخة وهمية قبل الحذف. غيّر الجلسة على B بعد إيصال A وقبل الإفراغ. يجب منع الإفراغ عند اختلاف الصف. اختبر رفض السيرفر وتكرار المعرّف في نسخة مستقلة. لا تتابع تجربة L1 على بيانات قابلة للاستخدام.
6. اختبر حذف طفل له جلسة نشطة ثم معلقة، واستبدال نسخة تستبعد جلسة مرتبطة، ثم دمج مشفر متكرر. يلزم بقاء الأصل وعدم تضخم التعارضات وعدم إرسال المعزول.
7. النجاح يتطلب تطابق السجلين مع الشيت بعد كل خطوة، صفًا واحدًا لكل جلسة سليمة، وعدم حدوث فقد أو تكرار أو ادعاء نجاح خاطئ. كل حذف إما مؤكد أو معلّق وله مسار استرداد مجرّب. أوقف فورًا عند فقد صامت، احتجاز غير قابل للاسترداد، تسرب إلى وجهة أخرى، أو أي بيانات حقيقية. اقطع اتصال المعمل واحفظ الأدلة محليًا ولا تعد المحاولة فوق الحالة الفاشلة. راجع النتيجة مع المالك قبل أي توسيع.
