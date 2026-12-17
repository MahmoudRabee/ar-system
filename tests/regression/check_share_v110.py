#!/usr/bin/env python3
"""يقيّم مخرجات test_share_v110.py (JSON) مقابل السلوك المعتمد في v1.1.0 — ويطلع عدد النجاح."""
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
C = [
 ("1 الشريط أحمر قبل أي نسخة", "لسه ما اتعملتش" in d["1_banner_before_any_backup"]),
 ("1 كارت التثبيت ظاهر في المتصفح", d["1_install_card_visible_in_browser"] is True),
 ("3 إلغاء المشاركة: النافذة مفتوحة ومفيش تسجيل «تمت»", d["3_after_cancel"]["modal_open"] and not d["3_after_cancel"]["external_marked"]),
 ("4 الملف المشارك .txt / text/plain / ar.session-tracker.backup / بصمة", d["4_shared_file"]["name"].endswith(".txt") and d["4_shared_file"]["type"] == "text/plain" and d["4_shared_file"]["format"] == "ar.session-tracker.backup" and d["4_shared_file"]["has_hash"]),
 ("5 الشريط أخضر بعد المشاركة", "🟢" in d["5_banner_after_share"] and d["5_external_method"] == "share"),
 ("6 تنبيه بعد 3 تسجيلات يفتح المشاركة", d["6_nudge_after_3"] and d["6_nudge_opens_share"]),
 ("7 فشل المشاركة ← تنزيل .arbak", d["7_fallback_download_name"].endswith(".arbak")),
 ("8 قائمة «حماية البيانات» بتعكس الحالة", any(x.startswith("ok:") for x in d["8_checklist"]) and len(d["8_checklist"]) >= 5),
 ("9 الاستعادة من .txt على جهاز جديد (9 أطفال + 3 جلسات)", d["9_restore_from_txt"] == {"children": 9, "sessions": 3}),
 ("10 بدون دعم مشاركة: زر تنزيل بس", d["10_backup_buttons"] == ["downloadBackup"]),
 ("11 كارت التثبيت مختفي في الوضع المثبّت", d["11_install_card_when_standalone"] is False),
 ("12 كارت آيفون (Safari 7 أيام) + الإخفاء يثبت", d["12_ios_card_mentions_safari_7days"] and d["12_card_hidden_after_dismiss_and_reload"]),
 ("Z مفيش أخطاء صفحة", not d["errors_main"] and not d["9_errors"] and not d["errors_ios"]),
]
for n, ok in C: print(("  ✓ " if ok else "  ✗ ") + n)
p = sum(1 for _, ok in C if ok); print(f"RESULT: {p}/{len(C)} passed")
json.dump([{"name": n, "pass": bool(ok)} for n, ok in C], open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sys.exit(0 if p == len(C) else 1)
