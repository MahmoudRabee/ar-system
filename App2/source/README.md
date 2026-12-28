# الكود المصدري — AR Session Tracker

> Designed & Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie

| الملف | المحتوى |
|---|---|
| `src/core.js` | النواة: التخزين (IndexedDB) والكتابة الذرية المُتحقق منها، التشفير الاختياري، الخطة الموحدة UTP، التخصصات، المستوردات، النسخ الاحتياطي، مؤشرات التقدم |
| `src/ui1.js` | الهيكل والتنقل، الرئيسية، ملف الطفل، الجلسة ونموذج تسجيلها |
| `src/childfile.js` | ملف الطفل: الحقول المكتوبة بالإيد (`child.file`) وملاحظات التقييم ومصدر كل معلومة، وصفحة الطفل ورسمة التقييم |
| `src/reports.js` | التقارير (طباعة / PDF) والتصدير CSV / JSON |
| `src/ui2.js` | باقي الشاشات، محرر الخطة، الأحداث، القفل، التشغيل |
| `src/styles.css` | التصميم (هوية AR، الوضع الداكن، الموبايل) |
| `src/sync.js` | **(1.2.0)** الربط مع المشرف: `Transport` (الإرسال لـ Google Apps Script) + `Sync` (كود الربط، الإيصالات، الطابور، إعادة المحاولة، العلامات) + شاشة الربط |
| `assets.json` | صور الهوية المعتمدة المستخدمة (أيقونة التطبيق، رمز AR، التوقيع) |
| `build.py` | يجمّع كل ده في ملف HTML واحد في `dist/` |
| `history/patch_v120.py` | سجل: السكربت اللي حوّل كود 1.1.0 لـ 1.2.0 (الكود في `src/` متعدّل بالفعل — **ما تشغلوش تاني**؛ موجود للمراجعة) |

**التجميع:** `python3 build.py` (يحتاج Python 3 و Node.js) — الناتج في `dist/` مطابق حرفياً للملف المسلَّم `AR-Session-Tracker.html`. مكتبة التمارين ومراحل العلاج بتتنسخ وقت التجميع **من ملف التطبيق 1 نفسه** (نفس أرقام التمارين)، فأي تحديث للمكتبة هناك بينتقل بإعادة التجميع.

**إضافة تخصص جديد:** `Domains.register({id, label, status:"ready", response:[…], assist:[…], behaviorTags, difficultyTags, phases, library})` في `core.js` — بدون تغيير في البيانات أو الشاشات.
**إضافة صيغة استيراد:** `Importers.register({id, label, test(file, text), read(text, file, ctx)})` ترجع خطط UTP.

**طبقة إرسال جديدة (مستقبلاً):** أي كائن بنفس واجهة `Transport.google` — `{id, URL_RE, post(url, body, timeout)}` — يرجّع `{ok:true, acks:[{id, rev, status}]}` أو يرمي خطأ فيه `kind` (`network` · `timeout` · `server` · `auth` · `busy`)، وبعدين `Sync.transport = …`. باقي التطبيق ما بيتغيرش. صيغة الرسائل في `docs/DATA-FORMATS.md` (القسم 9).
