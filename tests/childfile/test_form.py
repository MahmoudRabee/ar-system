"""The add / edit child form. Invented data only."""
from base import AppTest

ALL = dict(cfName="طفل تجربة", cfDob="2020-03-05", cfJoined="2026-01-10", cfDx="تشخيص", cfRef="إحالة",
           cfN1="حمل", cfN2="ولادة", cfN3="بعد", cfOther="أخرى", cfScr="ساعتين")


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
