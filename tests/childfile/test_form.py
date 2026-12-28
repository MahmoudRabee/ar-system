"""The add / edit child form. Invented data only."""
from base import DRAWN, ROOT, AppTest
from test_trial import TRIAL

CHANGED = "الخانة دي اتغيّرت في الملف بعد ما كتبت. المحفوظ دلوقتي: «%s». لو حفظت، اللي كتبته هياخد مكانه."
EMPTIED = "الخانة دي اتغيّرت في الملف بعد ما كتبت، وبقت فاضية. لو حفظت، اللي كتبته هياخد مكانه."

ALL = dict(cfName="طفل تجربة", cfDob="2020-03-05", cfJoined="2026-01-10", cfDx="تشخيص", cfRef="إحالة",
           cfN1="حمل", cfN2="ولادة", cfN3="بعد", cfOther="أخرى", cfScr="ساعتين")

ASK = "الكلام ده لنفس الطفل؟"
ASK_TEXT = "فيه خانات لسه فيها كلام كتبته قبل كده عن «%s»، والاسم دلوقتي «%s»."
ANSWERS = ["طفل تاني، امسح الكلام القديم", "نفس الطفل، احفظ", "رجوع"]


class FormTest(AppTest):

    def test_name_alone_is_enough(self):          # criterion 9
        p = self.open("#/childform/new")
        self.fill(p, cfName="طفل تجربة")
        cid = self.save(p)
        self.assertEqual(self.js(p, "location.hash"), "#/child/" + cid)
        self.assertNotIn("file", self.stored(p, cid))

    def test_all_fields_are_stored(self):          # criteria 9, 12
        p = self.open("#/childform/new")
        self.fill(p, **ALL)
        p.check("#cfTv")
        p.check("#cfMob")
        f = self.stored(p, self.save(p))["file"]
        self.assertEqual({k: f[k]["v"] for k in f},
            {"joined": "2026-01-10", "dx": "تشخيص", "ref": "إحالة", "n1": "حمل", "n2": "ولادة", "n3": "بعد", "note": "أخرى",
             "scr": {"tv": True, "mob": True, "pc": False, "note": "ساعتين"}})

    def test_only_the_changed_field_gets_a_new_date(self):          # criteria 11, 14
        p = self.open("#/childform/new", now="2026-12-20T10:00:00")
        self.fill(p, **ALL)
        cid = self.save(p)
        p.clock.set_fixed_time("2026-12-28T10:00:00")
        self.go(p, "#/childform/edit/" + cid)
        self.fill(p, cfDx="تشخيص تاني")
        self.save(p)
        self.assertEqual(
            {k: x["at"][:10] for k, x in self.stored(p, cid)["file"].items() if k in ("dx", "ref", "joined")},
            {"dx": "2026-12-28", "ref": "2026-12-20", "joined": "2026-12-20"})

    def test_wrong_dates_are_refused(self):
        for box, value, words in (("cfJoined", "2027-01-01", "لسه ما جاش"), ("cfDob", "2027-01-01", "لسه ما جاش"),
                                  ("cfJoined", "2019-01-01", "قبل تاريخ ميلاد")):
            p = self.open("#/childform/new", now="2026-12-28T10:00:00")
            self.fill(p, **dict(ALL, **{box: value}))
            p.click("[data-a=saveChild]")
            self.assertIn(words, p.inner_text(".cf-err"))
            self.assertEqual(self.js(p, "ARST.Repo.childList().length"), 0)

    def test_order_message_goes_when_either_date_changes(self):
        for box, value in (("cfDob", "2018-01-01"), ("cfJoined", "2021-01-01")):
            p = self.open("#/childform/new", now="2026-12-28T10:00:00")
            self.fill(p, cfName="طفل تجربة", cfDob="2020-01-01", cfJoined="2019-01-01")
            p.click("[data-a=saveChild]")
            p.fill("#cfDx", "تشخيص")          # another box leaves it there
            self.assertIn("قبل تاريخ ميلاد", p.inner_text(".cf-err"))
            p.fill("#" + box, value)
            self.assertEqual(p.locator(".cf-err").count(), 0, box)
            self.assertEqual(p.locator("#cfCard [aria-invalid], #cfJoined[aria-describedby]").count(), 0, box)

    def test_remove_photo_shows_only_with_a_photo(self):
        photo = ("data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==")
        p = self.open("#/childform/new")
        remove = p.locator("[data-a=photoRm]")
        self.assertFalse(remove.is_visible())
        cid = self.child(p, name="طفل تجربة", photo=photo)
        self.go(p, "#/childform/edit/" + cid)
        self.assertTrue(remove.is_visible())
        remove.click()
        self.assertFalse(remove.is_visible())

    def test_specialist_chosen_on_the_device_is_stored(self):
        p = self.open()
        me = self.js(p, "async()=>{const s=await Staff.add('أخصائي وهمي','specialist',true);return {id:s.id,name:s.name}}")
        self.go(p, "#/childform/new")
        self.fill(p, cfName="طفل تجربة", cfDx="تشخيص")
        self.assertEqual(self.stored(p, self.save(p))["file"]["dx"]["by"], me)

    def test_line_breaks_in_typed_text_are_kept(self):
        text = "سطر أول\n\nسطر تالت"
        p = self.open("#/childform/new")
        self.fill(p, cfName="طفل تجربة", cfRef=text)
        cid = self.save(p)
        self.assertEqual(self.stored(p, cid)["file"]["ref"]["v"], text)
        self.assertIn(text, p.inner_text("[data-note=ref]"))
        self.go(p, "#/childform/edit/" + cid)
        self.assertEqual(p.input_value("#cfRef"), text)

    def test_new_and_edit_forms_keep_their_own_unsaved_text(self):
        p = self.open()
        edit = "#/childform/edit/" + self.child(p, name="طفل أول")
        self.go(p, "#/childform/new")
        self.fill(p, cfDx="كلام الجديد")
        self.leave_and_open(p, edit)
        self.assertEqual((p.locator(".cf-draft").count(), p.input_value("#cfDx")), (0, ""))
        self.fill(p, cfRef="كلام القديم")
        self.leave_and_open(p, "#/childform/new")
        self.assertEqual((p.input_value("#cfDx"), p.input_value("#cfRef")), ("كلام الجديد", ""))
        self.leave_and_open(p, edit)
        self.assertEqual((p.input_value("#cfDx"), p.input_value("#cfRef")), ("", "كلام القديم"))

    def test_half_typed_date_is_refused(self):          # Review Focus 2
        p = self.open("#/childform/new")
        self.fill(p, cfName="طفل تجربة")
        p.locator("#cfJoined").press_sequentially("12")
        p.click("[data-a=saveChild]")
        self.assertIn("التاريخ مش كامل", p.inner_text(".cf-err"))
        self.assertEqual(self.js(p, "ARST.Repo.childList().length"), 0)

    def test_similar_name_warns_before_saving(self):          # criterion 10
        p = self.open()
        self.child(p, name="طفل تجربة")
        self.go(p, "#/childform/new")
        self.fill(p, cfName="طفل تجربه")
        p.click("[data-a=saveChild]")
        p.get_by_text("الاسم ده شبه طفل موجود").wait_for()
        self.assertEqual(self.js(p, "ARST.Repo.childList().length"), 1)

    def test_assessment_notes_cannot_be_edited_here(self):          # criterion 13
        p = self.open()
        cid = self.sample(p)
        self.go(p, "#/childform/edit/%s/case" % cid)
        self.assertIn("تأخر في الانتباه", p.inner_text("[data-ro=ref]"))
        self.assertEqual(p.locator("#cfRef").count(), 0)
        self.assertEqual(p.input_value("#cfDx"), "")

    def test_unsaved_text_is_still_there(self):          # Review Focus 1
        p = self.open("#/childform/new")
        self.fill(p, cfName="طفل تجربة", cfRef="كلام طويل")
        leave = lambda: (self.go(p, "#/"), self.go(p, "#/childform/new"))
        lock = lambda: self.js(p, "()=>{ARST.UI.$('#view').innerHTML='';return ARST.UI.render()}")          # what the auto-lock does to the page
        for away in (leave, lock):
            away()
            self.assertEqual((p.input_value("#cfName"), p.input_value("#cfRef")), ("طفل تجربة", "كلام طويل"))
        p.click("[data-a=cfDrop]")
        self.assertEqual(p.input_value("#cfRef"), "")
        self.assertEqual(self.js(p, "ARST.Repo.childList().length"), 0)

    def test_new_boxes_have_voice_typing(self):
        p = self.open("#/childform/new")
        for i in ("cfDx", "cfRef", "cfN1", "cfN2", "cfN3", "cfOther", "cfScr"):
            self.assertEqual(p.locator("#%s + .vmic" % i).count(), 1, i)

    def leave_and_open(self, page, hash):
        self.go(page, "#/")
        self.go(page, hash)

    def test_notice_names_the_child_it_was_typed_for(self):
        name = "طفل <b>" + "ط" * 80          # code-like, and one very long word
        p = self.open("#/childform/new")
        self.fill(p, cfName=name, cfN2="ولادة الطفل الأول")
        self.leave_and_open(p, "#/childform/new")
        for _ in ("as opened", "after another name is typed over it"):
            self.assertEqual(p.inner_text(".cf-draft span"), "ده اللي كتبته عن «%s» ولسه ما اتحفظش." % name)
            self.assertEqual(p.inner_text(".cf-draft bdi"), name)
            self.fill(p, cfName="طفل تاني")
            self.leave_and_open(p, "#/childform/new")
        self.assertEqual(self.js(p, "document.documentElement.scrollWidth-document.documentElement.clientWidth"), 0)
        p.click("[data-a=cfDrop]")          # a fresh start takes the next name
        self.fill(p, cfName="طفل تاني")
        self.leave_and_open(p, "#/childform/new")
        self.assertIn("«طفل تاني»", p.inner_text(".cf-draft span"))

    def test_notice_stays_without_a_name_when_none_was_typed(self):
        p = self.open("#/childform/new")
        self.fill(p, cfRef="ملاحظة")
        self.leave_and_open(p, "#/childform/new")
        for _ in ("as opened", "after a name is typed"):
            self.assertEqual(p.inner_text(".cf-draft span"), "ده اللي كتبته ولسه ما اتحفظش.")
            self.fill(p, cfName="طفل تاني")
            self.leave_and_open(p, "#/childform/new")

    def test_unsaved_text_stays_with_its_own_child(self):
        p = self.open()
        a, b = ("#/childform/edit/" + self.child(p, name=n) for n in ("طفل أول", "ولد تاني"))
        self.go(p, a)
        self.fill(p, cfDx="كلام الأول")
        self.leave_and_open(p, b)
        self.assertEqual((p.locator(".cf-draft").count(), p.input_value("#cfDx")), (0, ""))
        self.leave_and_open(p, a)
        self.assertEqual((p.locator(".cf-draft").count(), p.input_value("#cfDx")), (1, "كلام الأول"))

    def test_saving_clears_the_unsaved_text(self):
        p = self.open("#/childform/new")
        self.fill(p, cfName="طفل تجربة", cfRef="إحالة")
        cid = self.save(p)
        self.go(p, "#/childform/new")
        self.assertEqual((p.locator(".cf-draft").count(), p.input_value("#cfName"), p.input_value("#cfRef")), (0, "", ""))
        self.go(p, "#/childform/edit/" + cid)
        self.fill(p, cfDx="تشخيص")
        self.save(p)
        self.go(p, "#/childform/edit/" + cid)
        self.assertEqual(p.locator(".cf-draft").count(), 0)

    def test_changing_only_the_name_leaves_the_file_alone(self):
        p = self.open()
        cid = self.sample(p)          # its assessment has a referral and notes of its own
        self.put_file(p, cid, {"ref": self.hand("إحالة بالإيد"), "dx": self.hand("تشخيص"),
                               "scr": self.hand({"tv": True, "mob": False, "pc": True, "note": "ساعة"})})
        before = self.stored(p, cid)["file"]
        self.go(p, "#/childform/edit/" + cid)
        self.fill(p, cfName="اسم جديد (وهمي)")
        self.save(p)
        after = self.stored(p, cid)
        self.assertEqual((after["name"], after["file"]), ("اسم جديد (وهمي)", before))

    def two_tabs(self, typed, other, **child):
        """Tab A types `typed` and leaves the form. Tab B saves `other`. Tab A opens the form again."""
        a = self.open()
        cid = self.child(a, name="طفل تجربة", **child)
        form = "#/childform/edit/" + cid
        self.go(a, form)
        b = self.open(form, ctx=a.context)
        self.fill(b, **other)
        self.save(b)
        a.wait_for_function("id=>ARST.Repo.children.get(id)._rev>1", arg=cid)          # tab A has reloaded
        self.fill(a, **typed)
        self.leave_and_open(a, form)
        return a, cid, form

    def said(self, p, box_id):
        """What a screen reader is told about a box."""
        return self.js(p, """id=>(document.getElementById(id).getAttribute('aria-describedby')||'').split(' ')
            .map(i=>{const e=document.getElementById(i);return e?e.textContent:''}).join(' ').trim()""", box_id)

    def test_newer_saved_value_is_shown_under_the_unsaved_text(self):
        a, cid, form = self.two_tabs(dict(cfDx="من تبويب أ", cfNotes="ملاحظة أ"),
                                     dict(cfDx="من تبويب ب", cfNotes="ملاحظة ب\nسطر تاني"))
        for again in ("opened", "after more typing", "after passing through the saved value"):
            self.assertEqual(a.locator(".cf-was").all_text_contents(),
                             [CHANGED % "من تبويب ب", CHANGED % "ملاحظة ب\nسطر تاني"], again)
            self.assertEqual(self.said(a, "cfDx"), CHANGED % "من تبويب ب", again)
            self.assertEqual(self.said(a, "cfNotes"), CHANGED % "ملاحظة ب\nسطر تاني", again)
            self.assertIn("\nسطر تاني", a.inner_text(".cf-was >> nth=1"), again)          # line breaks kept
            self.assertEqual(a.input_value("#cfDx")[:10], "من تبويب أ", again)
            if again == "after passing through the saved value":
                break
            if again == "after more typing":
                a.fill("#cfDx", "من تبويب ب")          # for a moment the box holds the saved value
                a.fill("#cfNotes", "ملاحظة ب\nسطر تاني")
            a.fill("#cfDx", "من تبويب أ وزيادة")
            a.fill("#cfNotes", "ملاحظة أ وزيادة")
            self.leave_and_open(a, form)
        self.save(a)
        s = self.stored(a, cid)
        self.assertEqual((s["file"]["dx"]["v"], s["notes"]), ("من تبويب أ وزيادة", "ملاحظة أ وزيادة"))

    def test_value_emptied_elsewhere_is_said(self):
        a, _, _ = self.two_tabs(dict(cfDx="من تبويب أ"), dict(cfDx=""), file={"dx": self.hand("قديم")})
        self.assertEqual(self.said(a, "cfDx"), EMPTIED)
        self.assertEqual(a.locator(".cf-was").count(), 1)
        a.click("[data-a=cfDrop]")
        self.assertEqual((a.locator(".cf-was").count(), self.said(a, "cfDx")), (0, ""))

    def test_no_line_when_another_box_changed(self):
        a, _, _ = self.two_tabs(dict(cfDx="من تبويب أ"), dict(cfLabel="مجموعة"))
        self.assertEqual((a.locator(".cf-draft").count(), a.locator(".cf-was").count()), (1, 0))

    def test_newer_value_in_words(self):
        long = '<img src=x onerror="window.hit=1">' + "ط" * 300
        a, _, _ = self.two_tabs(dict(cfName="اسم من أ", cfSex="m", cfJoined="2026-02-01", cfRef="كلام أ"),
                                dict(cfName="اسم من ب", cfSex="f", cfJoined="2026-03-05", cfRef=long))
        joined = self.js(a, "ARST.U.fmtDate('2026-03-05')")
        for box, value in (("cfName", "اسم من ب"), ("cfSex", "أنثى"), ("cfJoined", joined), ("cfRef", long)):
            self.assertEqual(self.said(a, box), CHANGED % value, box)
        self.assertTrue(a.locator("#cfRef").is_visible())          # the folded part opened
        self.assertIsNone(self.js(a, "window.hit??null"))
        self.assertEqual(self.js(a, "document.documentElement.scrollWidth-document.documentElement.clientWidth"), 0)
        # a date message on the same box doesn't take the line away
        a.fill("#cfDob", "2026-04-01")
        a.click("[data-a=saveChild]")
        self.assertEqual(self.said(a, "cfJoined"),
                         CHANGED % joined + " التاريخ ده قبل تاريخ ميلاد الطفل. راجع التاريخين.")
        a.fill("#cfJoined", "2026-04-02")
        self.assertEqual(self.said(a, "cfJoined"), CHANGED % joined)

    def test_unsaved_text_survives_the_password_lock(self):
        password = "test-only-password"
        p = self.open()
        self.js(p, "async pass=>{await ARST.Sec.migrate({enabled:true,pass})}", password)
        self.go(p, "#/childform/new")
        self.fill(p, cfRef="كلام قبل القفل")
        self.js(p, "()=>{ARST.Idle.lockNow()}")          # not awaited: it waits for the password
        p.fill("#lkIn", password)
        self.assertEqual(p.locator("#cfRef").count(), 0)          # the form really left the page
        p.click("#lkGo")
        self.assertEqual(p.input_value("#cfRef"), "كلام قبل القفل")

    # ----- text typed for one child, saved under another name -----

    def left(self, name="طفل أول", day=None, **boxes):
        """The new-child form filled in, left, and opened again."""
        p = self.open("#/childform/new")
        self.fill(p, cfName=name, **boxes)
        if day is not None:
            p.check("#cfDays input[value='%d']" % day)
        self.leave_and_open(p, "#/childform/new")
        return p

    def press(self, p, answer):
        p.click("#modal button:text-is('%s')" % answer)

    def asked(self, p, old, new):
        p.click("[data-a=saveChild]")
        p.locator("#mTitle").wait_for()
        self.assertEqual(p.inner_text("#mTitle"), ASK)
        self.assertEqual(p.inner_text("#modal .mbody"), ASK_TEXT % (old, new))
        self.assertEqual(p.locator("#modal .mbtns button").all_inner_texts(), ANSWERS)

    def children(self, p):
        return self.js(p, "ARST.Repo.childList().length")

    def test_another_name_over_old_text_asks_first(self):
        p = self.left(cfDx="تشخيص الأول")
        self.fill(p, cfName="ولد تاني")
        for close in (lambda: self.press(p, "رجوع"), lambda: p.keyboard.press("Escape")):
            self.asked(p, "طفل أول", "ولد تاني")
            close()
            self.assertEqual((self.children(p), p.input_value("#cfName"), p.input_value("#cfDx"), p.locator(".cf-draft").count()),
                             (0, "ولد تاني", "تشخيص الأول", 1))

    def test_another_child_clears_the_old_text_only(self):
        p = self.left(cfDob="2020-03-05", cfJoined="2026-01-10", cfDx="تشخيص الأول", cfSex="m", cfLabel="مجموعة الأول",
                      cfTime="10:30", cfNotes="ملاحظة الأول", cfRef="إحالة الأول", cfTv=True, cfScr="شاشات الأول", day=0)
        self.fill(p, cfName="ولد تاني", cfN1="حمل التاني")
        self.asked(p, "طفل أول", "ولد تاني")
        self.press(p, ANSWERS[0])
        self.assertEqual((self.children(p), p.locator("#modal:visible").count(), p.locator(".cf-draft").count()), (0, 0, 0))
        for box in ("cfDob", "cfJoined", "cfDx", "cfSex", "cfLabel", "cfTime", "cfNotes", "cfRef", "cfScr"):
            self.assertEqual(p.input_value("#" + box), "", box)
        self.assertEqual((p.locator("#cfTv").is_checked(), p.locator("#cfDays input:checked").count()), (False, 0))
        self.assertEqual((p.input_value("#cfName"), p.input_value("#cfN1")), ("ولد تاني", "حمل التاني"))
        self.leave_and_open(p, "#/childform/new")          # still kept, and no longer tied to the first name
        self.assertEqual((p.input_value("#cfN1"), p.input_value("#cfDx"), p.inner_text(".cf-draft bdi")),
                         ("حمل التاني", "", "ولد تاني"))
        c = self.stored(p, self.save(p))
        self.assertEqual({k: x["v"] for k, x in c["file"].items()}, {"n1": "حمل التاني"})
        self.assertEqual((c["dob"], c["sex"], c["label"], c["notes"], c.get("schedule")), ("", "", "", "", None))

    def test_after_clearing_save_does_not_ask(self):
        p = self.left(cfDx="تشخيص الأول")
        self.fill(p, cfName="ولد تاني")
        self.asked(p, "طفل أول", "ولد تاني")
        self.press(p, ANSWERS[0])
        self.assertNotIn("file", self.stored(p, self.save(p)))

    def test_same_child_saves_and_is_not_asked_again(self):
        p = self.open()
        self.child(p, name="ولد تاني")          # so the similar-name window follows
        self.go(p, "#/childform/new")
        self.fill(p, cfName="طفل أول", cfDx="تشخيص الأول")
        self.leave_and_open(p, "#/childform/new")
        self.fill(p, cfName="ولد تاني")
        self.asked(p, "طفل أول", "ولد تاني")
        self.press(p, ANSWERS[1])
        p.get_by_text("الاسم ده شبه طفل موجود").wait_for()
        self.press(p, "رجوع")
        for again in ("at once", "after leaving and coming back"):
            p.click("[data-a=saveChild]")
            p.locator("#mTitle").wait_for()
            self.assertEqual(p.inner_text("#mTitle"), "الاسم ده شبه طفل موجود", again)
            self.press(p, "رجوع")
            self.leave_and_open(p, "#/childform/new")
        p.click("[data-a=saveChild]")
        self.press(p, "إضافة طفل جديد برضه")
        p.wait_for_function("()=>location.hash.startsWith('#/child/')")
        cid = self.js(p, "location.hash").split("/")[2]
        self.assertEqual(self.stored(p, cid)["file"]["dx"]["v"], "تشخيص الأول")

    def test_text_typed_after_the_first_return_is_never_old(self):
        p = self.left(cfDx="تشخيص الأول", cfRef="إحالة الأول")
        self.fill(p, cfName="ولد تاني", cfN1="حمل التاني")
        self.leave_and_open(p, "#/childform/new")
        self.fill(p, cfN2="ولادة التاني")
        self.leave_and_open(p, "#/childform/new")
        self.fill(p, cfN3="بعد التاني")          # typing elsewhere keeps the rest as they are
        self.asked(p, "طفل أول", "ولد تاني")
        self.press(p, ANSWERS[0])
        self.assertEqual([p.input_value("#" + i) for i in ("cfDx", "cfRef", "cfN1", "cfN2", "cfN3")],
                         ["", "", "حمل التاني", "ولادة التاني", "بعد التاني"])

    def test_a_spelling_fix_does_not_ask(self):
        p = self.left("احمد  مصطفى", cfDx="تشخيص")
        self.fill(p, cfName="أحمد مصطفي")
        self.assertEqual(self.stored(p, self.save(p))["file"]["dx"]["v"], "تشخيص")

    def test_old_boxes_retyped_by_hand_do_not_ask(self):
        p = self.left(cfDx="تشخيص الأول", cfRef="إحالة الأول")
        self.fill(p, cfName="ولد تاني", cfDx="تشخيص التاني", cfRef="")
        self.assertEqual(self.stored(p, self.save(p))["file"]["dx"]["v"], "تشخيص التاني")

    def test_text_typed_without_a_name_does_not_ask(self):
        p = self.left("", cfDx="تشخيص")
        self.fill(p, cfName="ولد تاني")
        self.save(p)

    def test_old_text_asks_after_opening_the_existing_file(self):
        p = self.open()
        first = self.child(p, name="طفل تجربة")
        self.go(p, "#/childform/new")
        self.fill(p, cfName="طفل تجربة", cfDx="تشخيص الأول")
        p.click("[data-a=saveChild]")
        self.press(p, "افتح ملف «طفل تجربة»")
        p.wait_for_function("h=>location.hash===h", arg="#/child/" + first)
        self.go(p, "#/childform/new")
        self.fill(p, cfName="ولد تاني")
        self.asked(p, "طفل تجربة", "ولد تاني")

    def test_names_in_the_question_show_as_text(self):
        old, new = "طفل <b>" + "ط" * 80, "ولد <i>تاني</i>"
        p = self.left(old, cfDx="تشخيص")
        self.fill(p, cfName=new)
        self.asked(p, old, new)
        self.assertEqual(p.locator("#modal .mbody b, #modal .mbody i").count(), 0)
        self.assertEqual(self.js(p, "()=>{const m=document.querySelector('#modal .mbox');return m.scrollWidth-m.clientWidth}"), 0)

    def test_edit_form_never_asks(self):
        p = self.open()
        form = "#/childform/edit/" + self.child(p, name="طفل أول")
        self.go(p, form)
        self.fill(p, cfDx="تشخيص")
        self.leave_and_open(p, form)
        self.fill(p, cfName="ولد تاني")
        self.save(p)

    # ----- an offer on the child page opens the form at what it offers -----

    def tapped(self, p, child_id, offer):
        self.go(p, "#/child/" + child_id)
        p.get_by_role("link", name=offer).click()
        p.wait_for_function("()=>{if(!document.querySelector('#cfName'))return false;%s}" % DRAWN)
        p.wait_for_timeout(200)          # the backup reminder is filled in after the view

    def in_view(self, p, selector):
        """Between the lowest bar stuck to the top and the bar at the bottom, on screen, not scrolled there by the test."""
        top, bottom, over, under = self.js(p, """s=>{const r=document.querySelector(s).getBoundingClientRect(),
            bars=[...document.querySelectorAll('.chan-banner,.top')].map(e=>e.getBoundingClientRect().bottom);
            return [r.top,r.bottom,Math.max(...bars),document.querySelector('#nav').getBoundingClientRect().top]}""", selector)
        self.assertTrue(over <= top and bottom <= under, "%s is at %d-%d, the visible part is %d-%d" % (selector, top, bottom, over, under))

    BUILDS = (("ordinary", None), ("trial", TRIAL))

    def phone(self, html):
        self.assertTrue(html is None or (ROOT / html).is_file(),
                        "the trial copy isn't built. Run: AR_CHANNEL=trial .venv/Scripts/python App2/source/build.py")
        p = self.open(html=html)
        p.set_viewport_size({"width": 360, "height": 740})
        return p

    def test_an_offer_opens_the_form_at_its_box(self):
        dx, joined = self.hand("تشخيص"), self.hand("2026-01-10")
        for build, html in self.BUILDS:
            with self.subTest(build):
                p = self.phone(html)
                for offer, child, boxes in (
                        ("＋ ضيف التشخيص وتاريخ الالتحاق بالمركز", {}, ("#cfJoined", "#cfDx")),
                        ("＋ ضيف تاريخ الالتحاق بالمركز", {"file": {"dx": dx}}, ("#cfJoined",)),
                        ("＋ ضيف التشخيص", {"file": {"joined": joined}}, ("#cfDx",)),
                        ("＋ سجّل التعرض للشاشات", {"notes": "ملاحظة"}, ("#cfCase fieldset",))):
                    self.tapped(p, self.child(p, name="طفل تجربة", **child), offer)
                    for box in boxes:
                        self.in_view(p, box)
                    self.assertEqual(self.js(p, "document.activeElement.matches('input,textarea,select')"), False, offer)

    def test_referral_offer_and_plain_edit_stay_as_they_were(self):
        for build, html in self.BUILDS:
            with self.subTest(build):
                p = self.phone(html)
                empty = self.child(p, name="طفل تجربة")
                self.tapped(p, empty, "＋ ضيف دراسة الحالة")
                self.assertTrue(self.js(p, "location.hash").endswith("/case"))
                self.in_view(p, "#cfRef")
                done = self.child(p, name="طفل تاني", file={"dx": self.hand("تشخيص"), "joined": self.hand("2026-01-10")})
                self.tapped(p, done, "عدّل بيانات الطفل")
                self.assertEqual(self.js(p, "scrollY"), 0)
                for word in ("nothing", "constructor"):
                    self.go(p, "#/child/" + done)
                    self.js(p, "scrollTo(0,500)")
                    self.go(p, "#/childform/edit/%s/%s" % (done, word))
                    self.assertEqual(self.js(p, "scrollY"), 0, word)
