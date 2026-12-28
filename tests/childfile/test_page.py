"""The one-page child file: what a specialist sees after opening a child. Invented data only."""
import unittest
from urllib.parse import quote

from base import AppTest


class PageTest(AppTest):
    def test_child_opens_on_the_new_page(self):          # criterion 1
        p = self.open()
        self.sample(p)
        self.go(p, "#/")
        p.click("#kids .kid-main")
        p.locator("#kf-who").wait_for()
        self.assertEqual(p.locator(".seg").count(), 0)

    def test_needed_today_skips_an_absence(self):          # criterion 3
        p = self.open(now="2026-12-28T10:00:00")
        cid = self.child(p, name="طفل تجربة")
        self.session(p, cid, date="2026-12-20", next="تمرين التوازن")
        self.session(p, cid, date="2026-12-27", attendance="absent")
        self.go(p, "#/child/" + cid)
        t = p.inner_text("#kf-next")
        self.assertIn("تمرين التوازن", t)
        self.assertIn("لأن آخر جلسة كانت غياب", t)
        self.assertIn(self.js(p, "ARST.U.fmtDay('2026-12-20')"), t)

    def test_needed_today_says_why_it_is_an_older_session(self):          # criterion 3
        p = self.open(now="2026-12-28T10:00:00")
        for latest, why in (({"attendance": "excused"}, "، لأن آخر جلسة كانت اعتذار"),
                            ({"attendance": "present"}, "، لأن آخر جلسة مش مكتوب فيها المطلوب"),
                            ({"next": "تمرين المسك"}, "")):
            cid = self.child(p, name="طفل تجربة")
            self.session(p, cid, date="2026-12-20", next="تمرين التوازن")
            self.session(p, cid, date="2026-12-27", **latest)
            self.go(p, "#/child/" + cid)
            day = self.js(p, "d=>ARST.U.fmtDay(d)", "2026-12-27" if "next" in latest else "2026-12-20")
            self.assertEqual(p.inner_text("#kf-next p:last-child"), "من جلسة %s%s." % (day, why))

    def test_needed_today_from_another_year_says_the_year(self):
        p = self.open(now="2026-12-28T10:00:00")
        cid = self.child(p, name="طفل تجربة")
        self.session(p, cid, date="2025-01-05", next="تمرين قديم")
        self.go(p, "#/child/" + cid)
        self.assertEqual(p.inner_text("#kf-next p:last-child"), "من جلسة الأحد، 5 يناير 2025.")

    def test_joining_date_in_words(self):
        p = self.open(now="2026-12-28T10:00:00")
        cid = self.child(p, name="طفل تجربة")
        for joined, words in (("2026-12-28", "النهارده"), ("2026-12-27", "من يوم"), ("2026-12-26", "من يومين"),
                              ("2026-12-20", "من 8 أيام"), ("2026-12-01", "من 27 يوم"),
                              ("2024-12-28", "من سنتين"), ("2026-10-28", "من شهرين")):
            self.put_file(p, cid, {"joined": self.hand(joined)})
            self.go(p, "#/child/" + cid)
            self.assertTrue(p.inner_text("#kf-who dd >> nth=0").endswith("(%s)" % words),
                            "%s: %s" % (joined, p.inner_text("#kf-who dd >> nth=0")))

    def test_facts_changed_on_different_days_keep_their_own_source(self):          # criterion 14
        p = self.open()
        days = ("2026-12-20T09:00:00.000Z", "2026-12-01T09:00:00.000Z")
        cid = self.child(p, name="طفل تجربة", file={"dx": self.hand("تشخيص", days[0]),
                                                    "joined": self.hand("2026-01-10", days[1])})
        self.go(p, "#/child/" + cid)
        self.assertEqual(p.locator("#kf-who .src").all_inner_texts(),
                         ["مكتوب بالإيد، آخر تغيير " + self.js(p, "d=>ARST.U.fmtDate(d)", d) for d in days])

    def test_opened_part_is_closed_after_another_child(self):
        p = self.open()
        first = self.child(p, name="طفل أول", notes="ملاحظة")
        other = self.child(p, name="تاني خالص", notes="ملاحظة")
        opened = "()=>document.querySelector('#kf-case details').open"
        self.go(p, "#/child/" + first)
        p.click("#kf-case summary")
        self.js(p, "()=>ARST.UI.render()")
        self.assertTrue(self.js(p, opened))
        for cid in (other, first):
            self.go(p, "#/child/" + cid)
            self.assertFalse(self.js(p, opened), cid)

    def test_empty_child_gets_plain_lines(self):          # criteria 5, 11
        p = self.open()
        cid = self.child(p, name="طفل تجربة")
        self.go(p, "#/child/" + cid)
        self.assertEqual(p.locator("#kf-next").count(), 0)
        self.assertIn("ملف مكتوب بالإيد", p.inner_text("#kf-who"))
        self.assertIn("＋ ضيف التشخيص وتاريخ الالتحاق بالمركز", p.inner_text("#kf-who"))
        self.assertEqual(p.locator("#kf-who dt").count(), 0)
        self.assertIn("مفيش خطة للطفل ده", p.inner_text("#kf-goals"))
        self.assertIn("لسه ما اتسجلتش جلسات", p.inner_text("#kf-sessions"))

    def test_who_shows_every_basic_detail(self):          # criterion 9
        p = self.open(now="2026-12-28T10:00:00")
        cid = self.child(p, name="طفل تجربة", dob="2020-03-05", sex="m", label="المجموعة أ",
                         schedule={"days": [6], "time": "17:00"},
                         file={"dx": {"v": "تشخيص", "src": "hand", "at": "2026-12-28T08:00:00.000Z", "by": None},
                               "joined": {"v": "2026-01-10", "src": "hand", "at": "2026-12-28T08:00:00.000Z", "by": None}})
        self.go(p, "#/child/" + cid)
        t = p.inner_text("#kf-who")
        for w in ("ذكر", "المجموعة أ", "السبت", "17:00", "تشخيص", "من 11 شهراً", "مكتوبين بالإيد، آخر تغيير"):
            self.assertIn(w, t)

    def test_everything_on_the_old_tabs_is_one_tap_away(self):          # criterion 6
        p = self.open()
        cid = self.sample(p)
        self.session(p, cid)
        self.go(p, "#/child/" + cid)
        for tab in ("plan", "sessions", "progress"):
            p.click('#kf a[href="#/child/%s/%s"]' % (quote(cid, safe=""), tab))
            p.locator(".seg a.on").wait_for()
            p.click(".back")
            p.locator("#kf-who").wait_for()
        p.click("#kf [data-a=reportsMenu]")
        p.locator("#modal .mbox").wait_for()

    def test_goals_in_two_groups(self):
        p = self.open()
        cid = self.sample(p)
        g = self.js(p, "id=>ARST.Repo.activePlan.get(id).plan.goals", cid)
        self.go(p, "#/child/" + cid)
        near = [x["text"] for x in g if x["term"] != "long"]
        main = [x["text"] for x in g if x["term"] == "long"]
        box = p.locator("#kf-goals")
        self.assertIn("أهداف قريبة (%d)" % len(near), box.inner_text())
        self.assertIn("الأهداف الرئيسية (%d)" % len(main), box.inner_text())
        self.assertTrue(box.get_by_text(near[0]).is_visible())
        self.assertFalse(box.get_by_text(main[0]).is_visible())

    def test_imported_child_without_assessment(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة", source={"type": "external-csv"})
        self.go(p, "#/child/" + cid)
        self.assertIn("ملف جاي من استيراد", p.inner_text("#kf-who"))

    def test_waiting_plan_is_announced(self):
        p = self.open()
        cid = self.sample(p)
        self.js(p, "async id=>{const l=ARST.Repo.activePlan.get(id).plan;"
                   "await ARST.Repo.addPlanVersion(id,{...l,title:'خطة واردة'},{status:'inbox',source:{}})}", cid)
        self.go(p, "#/child/" + cid)
        p.click("#kf .bn a")
        p.locator("#versions").wait_for()

    def test_leaving_the_plan_editor_goes_back_to_the_plan(self):
        p = self.open()
        cid = self.sample(p)
        for way_out in ("#view .back", "[data-a=peCancel]"):
            self.go(p, "#/plan/" + quote(cid, safe=""))
            p.click(way_out)
            p.wait_for_function("()=>!location.hash.startsWith('#/plan/')&&!!document.querySelector('.seg a.on,#kf')")
            self.assertTrue(p.url.endswith("/plan"), "%s led to %s" % (way_out, p.url))

    def test_latest_three_sessions(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة")
        for d in ("01", "02", "03", "04"):
            self.session(p, cid, date="2026-12-" + d, attendance="excused" if d == "03" else "present",
                         activities=[] if d == "03" else [{"k": d, "title": "تمرين " + d, "response": 2}])
        self.go(p, "#/child/" + cid)
        t = p.locator("#kf-sessions .sess").all_inner_texts()
        self.assertEqual(len(t), 3)
        self.assertIn("تمرين 04", t[0])
        self.assertIn("حضر", t[0])
        self.assertIn("اعتذار", t[1])
        self.assertNotIn("✍️", t[0])          # Review Focus 5
        self.assertIn("كل الجلسات (4)", p.inner_text("#kf-sessions"))

    def test_missed_session_shows_the_reason_and_no_exercise(self):
        for attendance, word, note in (("absent", "غياب", "الأم اتصلت: الطفل عيان"), ("excused", "اعتذار", "عندهم سفر")):
            p = self.open()          # a fresh device each time, so no "already recorded today" question
            cid = self.sample(p)
            self.go(p, "#/session/new/" + quote(cid, safe=""))
            p.click("[data-a=att][data-v=%s]" % attendance)
            p.fill("#sfAbs textarea", note)
            p.click("#saveBtn")
            p.wait_for_function("()=>!location.hash.startsWith('#/session/new')")
            titles = self.js(p, "async id=>(await ARST.Repo.sessions({childId:id}))[0].activities.map(a=>a.title)", cid)
            self.assertTrue(titles, "the form should have pre-filled exercises")
            self.go(p, "#/child/" + cid)
            card = p.inner_text("#kf-sessions .sess")
            self.assertIn(word, card)
            self.assertIn(note, card)
            for title in titles:
                self.assertNotIn(title, card)

    def test_slow_load_leaves_the_next_page_alone(self):
        p = self.open()
        a, b = (self.child(p, name=n, notes="ملاحظة") for n in ("طفل أول", "تاني خالص"))
        # A's sessions arrive only when the test lets them
        self.js(p, """a=>{const own=ARST.Repo.sessions;ARST.Repo.sessions=async function(x){
            if(x&&x.childId===a){await new Promise(ok=>window.letA=ok);window.loadedA=true}
            return own.apply(this,arguments)}}""", a)
        self.js(p, "h=>{location.hash=h}", "#/child/" + a)
        p.wait_for_function("()=>!!window.letA")
        self.js(p, "h=>{location.hash=h}", "#/child/" + b)
        p.get_by_role("heading", name="تاني خالص").wait_for()
        p.click("#kf-case summary")
        self.js(p, "()=>window.letA()")
        p.wait_for_function("()=>window.loadedA")
        p.wait_for_timeout(500)          # what is left of A's load is a few database reads
        self.assertEqual(p.inner_text("#kf-who h1"), "تاني خالص")
        self.js(p, "()=>ARST.UI.render()")
        self.assertTrue(self.js(p, "()=>document.querySelector('#kf-case details').open"))

    def test_sending_marks_show_and_refresh(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة")
        self.session(p, cid)
        self.js(p, "()=>{const S=ARST.Sync;S.on=()=>true;S.kick=()=>{};S.run=async()=>{};S.stateOf=()=>'pending'}")
        self.go(p, "#/child/" + cid)
        mark = p.locator("#kf-sessions .cl[data-sid]")
        self.assertEqual(mark.inner_text(), "⏳")
        self.js(p, "()=>{ARST.Sync.stateOf=()=>'delivered';ARST.Sync.paint()}")
        self.assertEqual(mark.inner_text(), "☁️")

    def test_redraw_keeps_what_is_open(self):          # another tab saving anything redraws this page
        p = self.open()
        cid = self.sample(p)
        self.go(p, "#/child/" + cid)
        p.set_viewport_size({"width": 820, "height": 1000})
        p.click("#kf-goals summary")
        self.js(p, "()=>ARST.UI.render()")
        self.assertTrue(self.js(p, "()=>document.querySelector('#kf-goals details').open"))
        a, b = p.locator("#kf-prog").bounding_box(), p.locator("#kf-goals").bounding_box()
        self.assertNotEqual(a["x"], b["x"])          # still two columns

    def test_new_session_button_stays_in_reach(self):
        p = self.open()
        cid = self.sample(p)
        self.go(p, "#/child/" + cid)
        for y in (0, 99999):
            p.evaluate("y=>scrollTo(0,y)", y)
            b, n = p.locator("#kf-new").bounding_box(), p.locator("#nav").bounding_box()
            self.assertGreaterEqual(b["y"], 0)
            self.assertLessEqual(b["y"] + b["height"], n["y"])


if __name__ == "__main__":
    unittest.main()
