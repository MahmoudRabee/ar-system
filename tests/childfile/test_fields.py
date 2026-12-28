import unittest

from base import AppTest

OLD = {"dx": {"v": "تأخر لغوي", "src": "hand", "at": "2026-12-01T09:00:00.000Z", "by": {"id": "sp-1", "name": "أخصائي تجربة"}}}
STAMP = "([o,t])=>ARST.ChildFile.stamp(o,t)??null"


class FieldsTest(AppTest):
    def test_date_moves_only_for_a_real_change(self):
        p = self.open(now="2026-12-28T10:00:00")
        new = self.js(p, STAMP, [OLD, {"dx": " تأخر  لغوي ", "ref": "كلام جديد", "n1": ""}])
        self.assertEqual(new["dx"], OLD["dx"])
        self.assertEqual((new["ref"]["v"], new["ref"]["src"], new["ref"]["at"][:10]), ("كلام جديد", "hand", "2026-12-28"))
        self.assertIsNone(new["ref"]["by"])          # nobody picked a name on this device
        self.assertNotIn("n1", new)

    def test_missing_key_is_left_and_empty_value_is_removed(self):
        p = self.open()
        self.assertEqual(self.js(p, STAMP, [OLD, {}]), OLD)
        self.assertIsNone(self.js(p, STAMP, [OLD, {"dx": ""}]))
        self.assertIsNone(self.js(p, STAMP, [None, {"scr": {"tv": False, "mob": False, "pc": False, "note": "  "}}]))

    def test_assessment_notes_are_found_by_label_not_position(self):
        p = self.open()
        got = self.js(p, "a=>ARST.ChildFile.fromAssessment(a)", {"referral": "سبب وهمي", "observations":
            ["1.\u200f\u00a0مشاكل بعد الولادة :- صفراء", "2.\u200f\u00a0يفضل اللعب بمفرده", None, {"x": 1}]})
        self.assertEqual(got, {"ref": "سبب وهمي", "n1": "", "n2": "", "n3": "صفراء", "note": "يفضل اللعب بمفرده"})
        for odd in (None, {}, {"observations": None}):
            self.assertEqual(set(self.js(p, "a=>Object.values(ARST.ChildFile.fromAssessment(a))", odd)), {""})

    def test_typed_and_assessment_values_both_come_back(self):
        p = self.open()
        got = self.js(p, "([c,l])=>ARST.ChildFile.facts(c,l)", [{"file": {"ref": dict(OLD["dx"], v="مكتوب")}},
            {"assessment": {"date": "2026-11-10", "referral": "من التقييم"}}])
        self.assertEqual([(x["f"], x["src"], x["v"]) for x in got], [("ref", "test", "من التقييم"), ("ref", "hand", "مكتوب")])


class SampleHelperTest(AppTest):          # later tests rely on a second import replacing the plan
    def test_changed_sample_becomes_the_active_plan(self):
        p = self.open()
        cid = self.sample(p)

        def newer(d):
            plan = d["items"][0]["plan"]
            plan["goals"] = [{"id": "sg0", "term": "short", "text": "هدف جديد"}]          # fewer goals than before
            plan["assessment"]["referral"] = "سبب تاني"

        self.assertEqual(self.sample(p, newer), cid)
        got = self.js(p, "id=>{const a=ARST.Repo.activePlan.get(id);return [a.rec.localRev,a.plan.goals.length,a.plan.assessment.referral]}", cid)
        self.assertEqual(got, [2, 1, "سبب تاني"])

    def test_a_change_the_app_cannot_see_is_refused(self):
        p = self.open()

        def referral(d):
            d["items"][0]["plan"]["assessment"]["referral"] = "سبب تاني"

        def again(d):
            d["items"][0]["plan"]["assessment"]["referral"] = "سبب تالت"

        cid = self.sample(p, referral)          # a first import takes it
        with self.assertRaisesRegex(Exception, "change a goal"):
            self.sample(p, again)
        self.assertEqual(self.js(p, "id=>ARST.Repo.activePlan.get(id).plan.assessment.referral", cid), "سبب تاني")

    def test_a_view_that_throws_fails_the_test(self):
        p = self.open()
        self.js(p, "()=>{ARST.Views.boom=async()=>{throw new Error('boom')}}")
        self.go(p, "#/boom")
        with self.assertRaisesRegex(AssertionError, "boom"):
            self.tearDown()
        self.setUp()          # the error was expected: leave nothing for the real tearDown


if __name__ == "__main__":
    unittest.main()
