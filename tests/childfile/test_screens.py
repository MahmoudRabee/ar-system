"""The child page and form on a phone and a tablet, in light and dark. Invented data only."""
import unittest

from base import ROOT, AppTest

SHOTS = ROOT / ".local/shots/final"
LONG = "ط" * 300
WIDTHS = (360, 820)
BACKGROUND = {"light": "rgb(243, 246, 250)", "dark": "rgb(12, 21, 36)"}
# Blocks that hold typed or imported text. A one-line input scrolls its own text, so inputs are not listed.
PAGE_TEXT = ("#kf-who h1", "#kf-who .ch-t p", "#kf-who dd", ".kf-big", "#kf-goals li", ".kf-typed", "#kf-sessions .sb small")
FORM_TEXT = ("#cfCard h1", "#cfCard .cf-ro p", "#cfCard textarea")
# Names of the matching elements that are wider than their own box, or stick out of the card that holds them.
CLIPPED = """sel=>[...document.querySelectorAll(sel)].filter(e=>e.getClientRects().length).filter(e=>{
    const r=e.getBoundingClientRect(),c=e.closest('.card,.kf-fold').getBoundingClientRect();
    return e.scrollWidth>e.clientWidth||r.left<c.left-.5||r.right>c.right+.5}).map(e=>e.outerHTML.slice(0,80))"""
# [how many are shown, the ones under 40 px]
SHORT = """sel=>{const all=[...document.querySelectorAll(sel)].filter(e=>e.getClientRects().length);
    return [all.length,all.filter(e=>e.getBoundingClientRect().height<39.5).map(e=>e.outerHTML.slice(0,80))]}"""


class ScreensTest(AppTest):
    def full_child(self, p):
        def long_text(data):
            plan = data["items"][0]["plan"]
            plan["assessment"].update(referral="إحالة " + LONG,
                                      observations=["مشاكل أثناء الولادة: " + LONG, "ملاحظة " + LONG])
            for goal in plan["goals"]:
                goal["text"] += " " + LONG

        cid = self.sample(p, long_text)
        file = {k: self.hand("%s %s" % (k, LONG)) for k in ("dx", "ref", "n1", "n2", "n3", "note")}
        file["joined"] = self.hand("2026-01-10")
        file["scr"] = self.hand({"tv": True, "mob": True, "pc": True, "note": "ساعتين " + LONG})
        self.js(p, """async([id,more])=>{const c=ARST.Repo.children.get(id);
            await ARST.Repo.saveChild({...c,...more},{expectRev:c._rev});
            const plan=ARST.Repo.activePlan.get(id).plan;
            await ARST.Repo.addPlanVersion(id,{...plan,title:'خطة واردة'},{status:'inbox',source:{}})}""",
                [cid, {"name": "طفل " + LONG[:100], "label": LONG[:80], "notes": LONG, "file": file,
                       "schedule": {"days": [0, 2, 4], "time": "17:00"}}])
        self.session(p, cid, date="2026-12-01", next="تمرين " + LONG,
                     activities=[{"k": "a", "title": "نشاط " + LONG, "response": 2}])
        self.session(p, cid, date="2026-12-08", attendance="excused")
        self.session(p, cid, date="2026-12-15", attendance="absent", notes="ملاحظة " + LONG)
        return cid

    def fits(self, p, where, blocks=()):
        self.assertLessEqual(self.js(p, "document.documentElement.scrollWidth"), p.viewport_size["width"], where)
        for sel in blocks:
            self.assertGreater(p.locator(sel).count(), 0, "%s: nothing matches %s" % (where, sel))
            self.assertEqual(self.js(p, CLIPPED, sel), [], where)

    def tall_enough(self, p, where, sel):
        shown, short = self.js(p, SHORT, sel)
        self.assertGreater(shown, 0, "%s: nothing matches %s" % (where, sel))
        self.assertEqual(short, [], where)

    def open_parts(self, p):
        self.js(p, "()=>document.querySelectorAll('#view details').forEach(d=>d.open=true)")

    def columns(self, p, count):
        """Wait for the page to rearrange, then look at where the sections really are."""
        p.wait_for_function("two=>document.querySelector('.kf-body').classList.contains('two')===two", arg=count == 2)
        lefts = self.js(p, "()=>[...document.querySelectorAll('.kf-body .kf-sec')].map(e=>Math.round(e.getBoundingClientRect().x))")
        self.assertEqual(len(set(lefts)), count, lefts)

    def looks(self, p, name, check):
        """Run `check` at both widths in both themes, the way the default "follow the device" setting gets them."""
        for width in WIDTHS:
            p.set_viewport_size({"width": width, "height": 900})
            for theme in ("light", "dark"):
                p.emulate_media(color_scheme=theme)
                self.assertEqual(self.js(p, "getComputedStyle(document.body).backgroundColor"), BACKGROUND[theme])
                where = "%s-%d-%s" % (name, width, theme)
                check(width, where)
                p.screenshot(path=str(SHOTS / (where + ".png")), full_page=True)

    def child_page(self, p, blocks=()):
        def check(width, where):
            self.columns(p, 2 if width == 820 else 1)
            self.open_parts(p)
            self.fits(p, where, blocks)
            self.tall_enough(p, where, "#kf a, #kf button, #kf summary")
        return check

    def test_full_child(self):
        p = self.open()
        cid = self.full_child(p)
        self.go(p, "#/child/" + cid)
        self.assertIn("كانت غياب", p.inner_text("#kf-next"))
        check = self.child_page(p, PAGE_TEXT)

        def with_white_card(width, where):
            check(width, where)
            self.assertEqual(self.js(p, "getComputedStyle(document.querySelector('.kf-chart')).backgroundColor"),
                             "rgb(255, 255, 255)", where)

        self.looks(p, "full", with_white_card)
        for tab in ("plan", "sessions", "progress"):
            self.go(p, "#/child/%s/%s" % (cid, tab))
            self.tall_enough(p, tab, ".kf-back")

    def test_empty_child(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة")
        self.go(p, "#/child/" + cid)
        self.looks(p, "empty", self.child_page(p))

    def test_form_with_every_part_open(self):
        p = self.open()
        cid = self.full_child(p)
        form = "#/childform/edit/" + cid
        self.go(p, form)
        self.fill(p, cfRef="كلام لسه ما اتحفظش " + LONG)
        self.go(p, "#/")
        self.go(p, form)          # now the unsaved-text line and its button are there too

        def check(width, where):
            self.open_parts(p)
            self.fits(p, where, FORM_TEXT)
            self.tall_enough(p, where, "#cfCase summary")
            self.tall_enough(p, where, "#cfCase .cf-tick")
            self.tall_enough(p, where, "[data-a=cfDrop]")

        self.looks(p, "form", check)

    def test_card_for_unsaved_text(self):
        for name, boxes in (("card-named", {"cfName": "طفل " + LONG[:96]}), ("card-unnamed", {"cfDx": LONG[:150]})):
            p = self.open("#/childform/new")
            self.fill(p, **boxes)
            self.go(p, "#/")
            self.go(p, "#/childform/new")

            def check(width, where):
                self.fits(p, where, (".cf-ask .cf-said", ".cf-ask .btn"))
                self.tall_enough(p, where, ".cf-ask a, .cf-ask button")

            self.looks(p, name, check)

    def test_theme_chosen_in_the_settings(self):
        """The other way to get a theme: pick it in the app, whatever the device says."""
        p = self.open()
        cid = self.sample(p)
        for chosen, device in (("dark", "light"), ("light", "dark")):
            p.emulate_media(color_scheme=device)
            self.go(p, "#/settings")
            p.select_option("#sTheme", chosen)
            p.click("[data-a=saveSettings]")
            p.wait_for_function("t=>document.documentElement.dataset.theme===t", arg=chosen)
            self.go(p, "#/child/" + cid)
            self.assertEqual(self.js(p, "getComputedStyle(document.body).backgroundColor"), BACKGROUND[chosen])

    def test_turning_the_tablet_keeps_opened_parts(self):
        p = self.open()
        p.set_viewport_size({"width": 820, "height": 1000})
        cid = self.sample(p)
        self.go(p, "#/child/" + cid)          # drawn at 820 from the start
        self.columns(p, 2)
        p.click("#kf-goals summary")
        for width, count in ((360, 1), (820, 2)):
            p.set_viewport_size({"width": width, "height": 1000})
            self.columns(p, count)
            self.assertTrue(self.js(p, "()=>document.querySelector('#kf-goals details').open"), width)


if __name__ == "__main__":
    unittest.main()
