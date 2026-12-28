"""The assessment graph on the child page. Invented data only."""
import re
import unittest

from base import ROOT, AppTest

FALLBACK = "نتيجة التقييم موجودة في صفحة الخطة."


class GraphTest(AppTest):
    def test_same_senses_and_numbers_as_the_assessment_app(self):          # criterion 4
        app1 = next((ROOT / "App1-Sensory-Assessment").glob("*v9.1.0.html")).read_text(encoding="utf8")
        keys = dict(re.findall(r'(\w):"([a-z-]+)"', re.search(r"const PX_KEY=\{(.*?)\}", app1)[1]))
        order = [(n, keys[k]) for n, k in re.findall(r'\{n:"([^"]+)",r:find\("(\w)"\)\}', app1)]
        p = self.open()
        cid = self.sample(p)
        res = {r["key"]: r for r in self.js(p, "id=>ARST.Repo.activePlan.get(id).plan.assessment.results", cid)}
        self.go(p, "#/child/" + cid)
        self.assertEqual(len(order), 10)
        self.assertEqual(p.locator("#kf-graph-text li").all_text_contents(),
                         ["%s: فرط %d، نقص %d" % (n, res[k]["hyper"], res[k]["hypo"]) for n, k in order])
        self.assertIn(self.js(p, "ARST.U.fmtDate('2026-11-10')"), p.inner_text("#kf-graph"))

    def test_bars_carry_the_numbers_from_the_zero_line(self):          # criterion 4
        over = [15, 32, 48, 12, 27, 7, 6, 14, 9, 4]          # the sample's numbers, in the order the senses are drawn
        under = [45, 32, 16, 36, 8, 21, 8, 14, 4, 15]
        p = self.open()
        cid = self.sample(p)
        self.go(p, "#/child/" + cid)
        zero = float(p.locator('#kf-graph line[stroke="#475569"]').get_attribute("y1"))
        ratios = set()
        for side, numbers in (("over", over), ("under", under)):
            bars = self.js(p, """side=>[...document.querySelectorAll('#kf-graph rect[data-'+side+']')]
                .map(r=>[+r.getAttribute('data-'+side),r.x.baseVal.value,r.y.baseVal.value,r.height.baseVal.value])""", side)
            self.assertEqual([b[0] for b in bars], numbers, side)
            xs = [b[1] for b in bars]
            self.assertEqual(xs, sorted(xs, reverse=True), "first sense on the right")
            for n, _, y, h in bars:
                self.assertAlmostEqual(y + h if side == "over" else y, zero, places=3, msg="%s %d" % (side, n))
                ratios.add(round(h / n, 3))
        self.assertEqual(len(ratios), 1, "bar heights follow the numbers")

    def test_assessment_without_a_date_shows_no_date_line(self):
        p = self.open()
        cid = self.sample(p, lambda d: d["items"][0]["plan"]["assessment"].pop("date"))
        self.assertFalse(self.js(p, "id=>ARST.Repo.activePlan.get(id).plan.assessment.date||''", cid))
        self.go(p, "#/child/" + cid)
        self.assertEqual(p.locator("#kf-graph svg").count(), 1)
        self.assertEqual(p.locator("#kf-graph > p").count(), 0)
        self.assertNotIn("بتاريخ", p.inner_text("#kf-graph"))

    def test_words_are_readable_on_a_phone(self):          # criterion 7
        p = self.open()
        cid = self.sample(p)
        self.go(p, "#/child/" + cid)
        self.assertGreaterEqual(self.js(p, "(()=>{const s=document.querySelector('#kf-graph svg');"
                                           "return s.getBoundingClientRect().width/s.viewBox.baseVal.width*12})()"), 11)

    def test_incomplete_numbers_are_not_drawn(self):          # Review Focus 4
        def drop(d):
            d["items"][0]["plan"]["assessment"]["results"].pop()

        def text(d):
            d["items"][0]["plan"]["assessment"]["results"][0]["hyper"] = "<b>كتير</b>"

        def negative(d):
            d["items"][0]["plan"]["assessment"]["results"][0]["hypo"] = -1

        for change in (drop, text, negative):
            p = self.open()
            cid = self.sample(p, change)
            self.go(p, "#/child/" + cid)
            self.assertEqual(p.locator("#kf-graph svg").count(), 0)
            self.assertIn(FALLBACK, p.inner_text("#kf-graph"))
            self.assertEqual(p.locator("#kf-graph-text").count(), 0)
            p.click("#kf-graph a.kf-go")
            p.locator(".seg a.on").wait_for()
            self.assertTrue(p.url.endswith("/plan"))

    def test_no_assessment_says_so(self):          # criterion 5
        p = self.open()
        cid = self.child(p, name="طفل تجربة")
        self.go(p, "#/child/" + cid)
        self.assertIn("مفيش تقييم للطفل ده لسه", p.inner_text("#kf-graph"))


if __name__ == "__main__":
    unittest.main()
