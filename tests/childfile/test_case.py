"""Case study and screen exposure on the child page. Invented data only."""
import unittest

from base import AppTest


class CaseTest(AppTest):
    def test_order_of_the_whole_page(self):          # criterion 2, without the summary
        p = self.open()
        cid = self.sample(p)
        self.session(p, cid, next="تمرين")
        self.go(p, "#/child/" + cid)
        self.assertEqual(self.sections(p),
                         ["kf-who", "kf-next", "kf-prog", "kf-goals", "kf-graph", "kf-case", "kf-sessions"])

    def test_assessment_notes_keep_their_own_name(self):          # criterion 13
        p = self.open()
        cid = self.sample(p)
        self.go(p, "#/child/" + cid)
        t = p.inner_text("#kf-case")
        self.assertIn("سبب الإحالة", t)
        self.assertIn("من التقييم، " + self.js(p, "ARST.U.fmtDate('2026-11-10')"), t)
        self.assertNotIn("تأخر في الانتباه", p.inner_text("#kf-who"))
        p.click("#kf-case summary")
        self.assertIn("ولادة قيصرية", p.inner_text("[data-note=n2]"))

    def test_assessment_notes_alone_share_one_source_line(self):          # criterion 14
        p = self.open()
        cid = self.sample(p)
        self.go(p, "#/child/" + cid)
        line = "من التقييم، " + self.js(p, "ARST.U.fmtDate('2026-11-10')")
        self.assertEqual(p.locator("#kf-case .src").all_text_contents(), [line])
        self.assertEqual(p.locator("#kf-case > .src").count(), 1)

    def test_typed_and_assessment_values_both_show(self):
        p = self.open()
        cid = self.sample(p)
        self.put_file(p, cid, {"ref": self.hand("مكتوب هنا")})
        self.go(p, "#/child/" + cid)
        t = p.inner_text("#kf-case")
        for w in ("تأخر في الانتباه", "مكتوب هنا", "من التقييم،", "مكتوب بالإيد، آخر تغيير"):
            self.assertIn(w, t)
        # one block, assessment first, each with its own source line
        self.assertEqual(p.locator("[data-note=ref]").count(), 1)
        ref = p.inner_text("[data-note=ref]")
        self.assertLess(ref.index("تأخر في الانتباه"), ref.index("مكتوب هنا"))
        self.assertEqual(p.locator("[data-note=ref] h3").count(), 1)
        self.assertEqual(p.locator("[data-note=ref] .src").count(), 2)

    def test_one_source_line_when_all_agree(self):          # criterion 14
        p = self.open()
        cid = self.child(p, name="طفل تجربة", file={"ref": self.hand("أ"), "n1": self.hand("ب")})
        self.go(p, "#/child/" + cid)
        self.assertEqual(p.locator("#kf-case .src").count(), 1)
        self.assertIn("مكتوبة بالإيد، آخر تغيير", p.locator("#kf-case > .src").inner_text())

    def test_screens(self):          # criterion 12
        p = self.open()
        a = self.child(p, name="طفل أول",
                       file={"scr": self.hand({"tv": True, "mob": True, "pc": False, "note": "ساعتين"})})
        b = self.child(p, name="تاني خالص", file={"ref": self.hand("أ")})
        self.go(p, "#/child/" + a)
        t = p.inner_text("[data-note=scr]")
        self.assertIn("TV، موبايل / تابلت", t)
        self.assertIn("ساعتين", t)
        self.assertNotIn("لابتوب", t)
        self.go(p, "#/child/" + b)
        self.assertIn("مش متسجل.", p.inner_text("[data-note=scr]"))
        p.click("[data-note=scr] a")
        p.locator("#cfTv").wait_for(state="visible")

    def test_existing_notes_show_without_a_made_up_date(self):          # criterion 9
        p = self.open()
        cid = self.child(p, name="طفل تجربة", notes="ملاحظة قديمة")
        self.go(p, "#/child/" + cid)
        p.click("#kf-case summary")
        self.assertIn("ملاحظة قديمة", p.inner_text("[data-note=old]"))
        self.assertEqual(p.locator("[data-note=old] .src").count(), 0)

    def test_strange_text_is_harmless(self):          # Review Focus 3
        bad = '<img src=x onerror="window.hit=1">' + "ط" * 300
        p = self.open()
        cid = self.sample(p, lambda d: d["items"][0]["plan"]["assessment"].update(referral=bad, observations=[bad]))
        self.go(p, "#/child/" + cid)
        p.click("#kf-case summary")
        self.assertIn("<img", p.inner_text("#kf-case"))
        self.assertIsNone(self.js(p, "window.hit??null"))
        self.assertLessEqual(self.js(p, "document.documentElement.scrollWidth"), 360)

    def test_typed_strange_text_is_harmless(self):          # Review Focus 3, everything typed
        bad = '<img src=x onerror="window.hit=1">' + "ط" * 300
        p = self.open()
        cid = self.child(p, name="طفل تجربة", notes=bad, file={
            "ref": self.hand(bad), "n1": self.hand(bad),
            "scr": self.hand({"tv": True, "mob": False, "pc": False, "note": bad})})
        self.go(p, "#/child/" + cid)
        p.click("#kf-case summary")
        for f in ("ref", "n1", "scr", "old"):
            self.assertIn("<img", p.inner_text("[data-note=%s]" % f))
        self.assertEqual(p.locator("#kf-case img").count(), 0)
        self.assertLessEqual(self.js(p, "document.documentElement.scrollWidth"), 360)

    def test_old_notes_stop_the_shared_source_line(self):          # the page never claims a date for them
        p = self.open()
        cid = self.child(p, name="طفل تجربة", notes="ملاحظة قديمة",
                         file={"ref": self.hand("أ"), "n1": self.hand("ب")})
        self.go(p, "#/child/" + cid)
        self.assertEqual(p.locator("#kf-case > .src").count(), 0)
        for f in ("ref", "n1"):
            self.assertEqual(p.locator("[data-note=%s] .src" % f).count(), 1)
        self.assertEqual(p.locator("[data-note=old] .src").count(), 0)

    def test_fold_counts_blocks_and_stays_open(self):
        p = self.open()
        cid = self.sample(p)
        self.js(p, """async id=>{const c=ARST.Repo.children.get(id),
            f={v:'مكتوب هنا',src:'hand',at:'2026-12-20T09:00:00.000Z',by:null};
            await ARST.Repo.saveChild({...c,notes:'ملاحظة قديمة',file:{n2:f}},{expectRev:c._rev})}""", cid)
        self.go(p, "#/child/" + cid)
        self.assertEqual(p.locator("#kf-case details").count(), 1)
        n = p.locator("#kf-case details [data-note]").count()
        self.assertEqual(n, 5)          # pregnancy, birth, after birth, other notes, the child's old notes
        self.assertEqual(p.inner_text("#kf-case summary"), "باقي دراسة الحالة (%d)" % n)
        self.assertEqual(p.locator("[data-note=n2] .src").count(), 2)
        p.click("#kf-case summary")
        self.js(p, "()=>ARST.UI.render()")
        self.assertTrue(p.locator("[data-note=old]").is_visible())
        self.assertGreaterEqual(p.locator("#kf-case summary").bounding_box()["height"], 40)

    def test_only_old_notes(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة", notes="سطر أول\nسطر تاني")
        self.go(p, "#/child/" + cid)
        self.assertIn("مش متسجل.", p.inner_text("[data-note=scr]"))
        self.assertIn("＋ سجّل التعرض للشاشات", p.inner_text("[data-note=scr] a"))
        self.assertEqual(p.inner_text("#kf-case summary"), "باقي دراسة الحالة (1)")
        self.assertEqual(p.locator("#kf-case .src").count(), 0)
        self.assertNotIn("مفيش دراسة حالة", p.inner_text("#kf-case"))
        p.click("#kf-case summary")
        t = p.inner_text("[data-note=old]")
        self.assertIn("ملاحظات عن الطفل", t)
        self.assertIn("سطر أول\nسطر تاني", t)

    def test_nothing_written(self):          # criterion 11
        p = self.open()
        cid = self.child(p, name="طفل تجربة", notes="  \n ")
        self.go(p, "#/child/" + cid)
        t = p.inner_text("#kf-case")
        self.assertIn("دراسة الحالة والتعرض للشاشات", t)
        self.assertIn("مفيش دراسة حالة مكتوبة، والتعرض للشاشات مش متسجل.", t)
        self.assertEqual(p.locator("#kf-case details").count(), 0)
        link = p.locator("#kf-case a")
        self.assertEqual(link.inner_text(), "＋ ضيف دراسة الحالة")
        self.assertGreaterEqual(link.bounding_box()["height"], 40)
        link.click()
        p.locator("#cfTv").wait_for(state="visible")

    def test_no_fold_when_nothing_is_left_for_it(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة", file={
            "ref": self.hand("أ"), "scr": self.hand({"tv": False, "mob": False, "pc": False, "note": "ساعتين"})})
        self.go(p, "#/child/" + cid)
        self.assertEqual(p.locator("#kf-case details").count(), 0)
        self.assertIn("ساعتين", p.inner_text("[data-note=scr]"))
        self.assertEqual(p.locator("[data-note=scr] a").count(), 0)


if __name__ == "__main__":
    unittest.main()
