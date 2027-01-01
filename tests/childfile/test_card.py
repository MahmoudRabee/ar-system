"""The card that stands in for the new-child form while there is unsaved text. Invented data only."""
import unittest

from base import DRAWN, AppTest

NEW = "#/childform/new"
CARD, ON, FRESH = ".cf-ask", "[data-a=cfGo]", ".cf-ask [data-a=cfDrop]"
NAMED = "فيه كلام كتبته عن «%s» ولسه ما اتحفظش."
UNNAMED = "فيه كلام كتبته من غير اسم ولسه ما اتحفظش: «%s»"
CHOSEN = "فيه حاجات اخترتها من غير اسم ولسه ما اتحفظتش."
NOTE = "لو بدأت طفل تاني، الكلام ده هيتمسح."
LINE = "ده اللي كتبته ولسه ما اتحفظش."
PASS = "test-only-password"

TEXT = dict(cfDx="تشخيص الأول", cfLabel="مجموعة الأول", cfNotes="ملاحظة الأول", cfRef="إحالة الأول",
            cfN1="حمل الأول", cfN2="ولادة الأول", cfN3="بعد الأول", cfOther="أخرى الأول", cfScr="شاشات الأول")
CHOICES = dict(cfDob="2020-03-05", cfJoined="2026-01-10", cfSex="m", cfTime="10:30")
TICKS = dict(cfTv=True, cfMob=True, cfPc=True)


class CardTest(AppTest):
    def away(self, p, to=NEW):
        self.go(p, "#/")
        self.go(p, to)

    def first(self, p, **boxes):
        """Type about the first child, then leave the form and come back."""
        self.fill(p, **boxes)
        self.away(p)

    def go_on(self, p):
        """Tap «كمّل…» if the card is there, the way a person who isn't done with this child would."""
        if p.locator(ON).count():
            self.tap(p, ON)

    def second_child_is_clean(self, p, name="ولد تاني"):
        """Start the next child and save them: nothing of the first one may be in the stored record."""
        carded = p.locator(FRESH).count()
        if carded:
            self.tap(p, FRESH)
        self.fill(p, cfName=name)
        p.click("[data-a=saveChild]")
        p.wait_for_function("()=>location.hash.startsWith('#/child/')")
        c = self.stored(p, self.js(p, "location.hash").split("/")[2])
        self.assertEqual(
            (c["name"], c["dob"], c["sex"], c["label"], c["notes"], c.get("schedule"), c.get("file")),
            (name, "", "", "", "", None, None))
        self.assertEqual(carded, 1, "the card was not shown")

    def locked(self, p):
        """A real lock and unlock, then wait for the page to be drawn again."""
        self.js(p, "()=>{ARST.Idle.lockNow()}")          # not awaited: it waits for the password
        p.fill("#lkIn", PASS)
        p.click("#lkGo")
        p.wait_for_function("()=>{if(!document.querySelector('#lock').hidden)return false;%s}" % DRAWN)

    def with_password(self):
        p = self.open()
        self.js(p, "async pass=>{await ARST.Sec.migrate({enabled:true,pass})}", PASS)
        self.go(p, NEW)
        return p

    # ----- the paths that leaked -----

    def test_name_only_then_the_rest(self):
        p = self.open(NEW)
        self.first(p, cfName="طفل أول")
        self.go_on(p)
        self.first(p, cfDx="تشخيص الأول", cfRef="إحالة الأول", cfTv=True)
        self.second_child_is_clean(p)

    def test_name_and_birth_date_then_the_rest(self):
        p = self.open(NEW)
        self.first(p, cfName="طفل أول", cfDob="2020-03-05")
        self.go_on(p)
        self.first(p, cfDx="تشخيص الأول", cfRef="إحالة الأول")
        self.second_child_is_clean(p)

    def test_typed_before_the_name(self):
        p = self.open(NEW)
        self.first(p, cfDx="تشخيص الأول")
        self.go_on(p)
        self.first(p, cfName="طفل أول", cfRef="إحالة الأول")
        self.second_child_is_clean(p)

    def test_after_opening_the_existing_file(self):
        p = self.open()
        self.child(p, name="ولد تاني")
        self.go(p, NEW)
        self.first(p, cfName="طفل أول", cfDx="تشخيص الأول")
        self.go_on(p)
        self.fill(p, cfName="ولد تاني", cfDx="تشخيص التاني", cfRef="إحالة التاني")
        p.click("[data-a=saveChild]")
        p.click("#modal button:text-is('افتح ملف «ولد تاني»')")
        p.wait_for_function("()=>location.hash.startsWith('#/child/')")
        self.go(p, NEW)
        self.second_child_is_clean(p, name="بنت تالتة")

    def test_name_then_lock_then_the_rest(self):
        p = self.with_password()
        self.fill(p, cfName="طفل أول")
        self.locked(p)
        self.go_on(p)
        self.first(p, cfDx="تشخيص الأول", cfRef="إحالة الأول")
        self.second_child_is_clean(p)

    def test_every_kind_of_box_then_start_another(self):
        p = self.open(NEW)
        self.fill(p, cfName="طفل أول", **TEXT, **CHOICES, **TICKS)
        for day in (0, 2):
            p.check("#cfDays input[value='%d']" % day)
        self.away(p)
        self.second_child_is_clean(p)

    def test_continue_tapped_while_the_card_is_being_left(self):
        p = self.open(NEW)
        self.first(p, cfName="طفل أول", cfDx="تشخيص الأول")
        self.settle(p)
        # the address has changed and the next page isn't drawn yet, so the card is still there to tap
        self.js(p, "()=>{location.hash='#/';document.querySelector('[data-a=cfGo]').click()}")
        p.wait_for_function("()=>{if(document.querySelector('.cf-ask,#cfCard'))return false;%s}" % DRAWN)
        self.go(p, NEW)
        self.assertEqual((p.locator(CARD).count(), p.locator("#cfName").count()), (1, 0))

    # ----- continuing -----

    def test_continue_puts_everything_back_once_and_saving_stores_it(self):
        p = self.open(NEW)
        self.fill(p, cfName="طفل أول", **TEXT, **CHOICES, **TICKS)
        for day in (0, 2):
            p.check("#cfDays input[value='%d']" % day)
        self.away(p)
        self.assertEqual((p.locator("#cfName").count(), self.js(p, "ARST.UI.cf||null")), (0, None))
        for _ in ("first time", "left again"):
            self.tap(p, ON)
            self.assertEqual(p.locator(CARD).count(), 0)
            for box, value in dict(TEXT, cfName="طفل أول", **CHOICES).items():
                self.assertEqual(p.input_value("#" + box), value, box)
            for box in TICKS:
                self.assertTrue(p.locator("#" + box).is_checked(), box)
            self.assertEqual(p.locator("#cfDays input:checked").count(), 2)
            self.assertTrue(p.locator("#cfRef").is_visible())          # the folded part opened
            self.assertEqual(p.inner_text(".cf-draft span"), LINE)
            self.away(p)
            self.assertEqual((p.locator(CARD).count(), p.locator("#cfName").count()), (1, 0))
        self.tap(p, ON)
        c = self.stored(p, self.save(p))
        self.assertEqual((c["name"], c["dob"], c["sex"], c["label"], c["notes"], c["schedule"]),
                         ("طفل أول", "2020-03-05", "m", "مجموعة الأول", "ملاحظة الأول", {"days": [0, 2], "time": "10:30"}))
        self.assertEqual({k: x["v"] for k, x in c["file"].items()},
                         {"joined": "2026-01-10", "dx": "تشخيص الأول", "ref": "إحالة الأول", "n1": "حمل الأول",
                          "n2": "ولادة الأول", "n3": "بعد الأول", "note": "أخرى الأول",
                          "scr": {"tv": True, "mob": True, "pc": True, "note": "شاشات الأول"}})
        self.go(p, NEW)
        self.assertEqual((p.locator(CARD).count(), p.input_value("#cfName")), (0, ""))

    # ----- every way in -----

    def shows_card(self, p, how):
        p.wait_for_selector(CARD)          # a click or back changes the address before the old screen goes
        p.wait_for_function("()=>{if(location.hash!=='#/childform/new')return false;%s}" % DRAWN)
        self.assertEqual((p.locator(CARD).count(), p.locator("#cfName").count(), self.js(p, "ARST.UI.cf||null")),
                         (1, 0, None), how)

    def test_every_way_in_shows_the_card(self):
        p = self.with_password()
        self.child(p, name="طفل محفوظ")
        self.fill(p, cfName="طفل أول")
        for page in ("#/", "#/more"):
            self.go(p, page)
            p.click("#view a[href='%s']" % NEW)
            self.shows_card(p, page)
        p.go_back()
        p.wait_for_function("()=>location.hash==='#/more'&&!document.querySelector('.cf-ask')")
        p.go_forward()
        self.shows_card(p, "forward")
        self.go(p, "#/")
        p.go_back()
        self.shows_card(p, "back")
        self.tap(p, ON)
        self.js(p, "h=>ARST.UI.go(h)", NEW)
        self.shows_card(p, "UI.go to the same address")
        self.tap(p, ON)
        self.locked(p)
        self.shows_card(p, "after the lock")
        self.locked(p)
        self.shows_card(p, "after the lock, over the card")

    # ----- what the card says -----

    def said(self, p):
        return p.inner_text(CARD + " .cf-said")

    def test_card_with_a_name(self):
        p = self.open(NEW)
        self.first(p, cfName="  طفل <b>أول</b> ", cfDx="تشخيص")
        name = "طفل <b>أول</b>"
        self.assertEqual(self.said(p), NAMED % name)
        self.assertEqual(p.locator(CARD + " b").count(), 0)
        self.assertEqual(p.inner_text(CARD + " h1"), "طفل جديد")
        self.assertEqual(p.get_attribute(CARD + " a.back", "href"), "#/")
        self.assertEqual(p.inner_text(CARD + " a.back"), "→ رجوع")
        buttons = p.locator(CARD + " button")
        self.assertEqual(buttons.all_inner_texts(), ["كمّل بيانات «%s»" % name, "ابدأ طفل تاني"])
        self.assertEqual(buttons.nth(0).get_attribute("class"), buttons.nth(1).get_attribute("class"))
        for i in (0, 1):
            self.assertGreaterEqual(buttons.nth(i).bounding_box()["height"], 44)
        self.assertEqual(p.inner_text(CARD + " .small"), NOTE)
        self.assertFalse(self.js(p, "()=>!!document.activeElement.closest('.cf-ask')"))

    def test_name_typed_over_is_the_one_said(self):
        p = self.open(NEW)
        self.first(p, cfName="طفل أول")
        self.tap(p, ON)
        self.first(p, cfName="ولد تاني")
        self.assertEqual(self.said(p), NAMED % "ولد تاني")
        self.tap(p, ON)
        self.first(p, cfName="", cfDx="تشخيص")
        self.assertEqual(self.said(p), UNNAMED % "تشخيص")
        self.assertEqual(p.locator(CARD + " button").first.inner_text(), "كمّل اللي بدأته")

    def test_card_without_a_name_shows_the_first_text_in_the_form(self):
        p = self.open(NEW)
        self.first(p, cfScr="ساعتين", cfRef="<i>إحالة</i>", cfDob="2020-03-05", cfSex="m", cfTime="10:30")
        self.assertEqual(self.said(p), UNNAMED % "<i>إحالة</i>")
        self.assertEqual(p.locator(CARD + " i").count(), 0)
        self.tap(p, ON)
        self.first(p, cfDx="تشخيص")          # typed later, but higher up in the form
        self.assertEqual(self.said(p), UNNAMED % "تشخيص")

    def test_long_text_is_cut_after_60_characters(self):
        p = self.open(NEW)
        sixty = "ط" * 59 + "😀"          # the 60th character takes two UTF-16 units
        self.first(p, cfDx=sixty)
        self.assertEqual(self.said(p), UNNAMED % sixty)
        self.tap(p, ON)
        self.first(p, cfDx=sixty + "زيادة")
        self.assertEqual(self.said(p), UNNAMED % (sixty + "…"))

    def test_card_for_choices_only(self):
        for choose in (dict(cfDob="2020-03-05"), dict(cfSex="f"), dict(cfTime="10:30"), dict(cfTv=True), None):
            p = self.open(NEW)
            if choose:
                self.fill(p, **choose)
            else:
                p.check("#cfDays input[value='0']")
            self.away(p)
            self.assertEqual(self.said(p), CHOSEN, choose)
            self.assertEqual(p.locator(CARD + " button").first.inner_text(), "كمّل اللي بدأته")

    # ----- leaving the card -----

    def test_back_keeps_the_text(self):
        p = self.open(NEW)
        self.first(p, cfName="طفل أول", cfDx="تشخيص الأول")
        p.click(CARD + " a.back")
        p.wait_for_function("()=>location.hash==='#/'&&!document.querySelector('.cf-ask')")
        self.go(p, NEW)
        self.tap(p, ON)
        self.assertEqual((p.input_value("#cfName"), p.input_value("#cfDx")), ("طفل أول", "تشخيص الأول"))

    def test_starting_another_drops_the_text(self):
        p = self.open()
        self.child(p, name="طفل محفوظ")
        self.go(p, NEW)
        self.first(p, cfName="طفل أول", cfDx="تشخيص الأول")
        self.tap(p, FRESH)
        self.assertEqual((p.locator(CARD).count(), p.locator(".cf-draft").count(),
                          p.input_value("#cfName"), p.input_value("#cfDx")), (0, 0, "", ""))
        p.click("#cfCard a.back")
        p.wait_for_function("()=>location.hash==='#/'&&!document.querySelector('#cfCard')")
        p.click("#view a[href='%s']" % NEW)
        p.wait_for_selector("#cfName")
        self.assertEqual(p.locator(CARD).count(), 0)

    # ----- the second tap of a double tap lands on what the first one has just drawn -----

    def touch(self):
        """A 360x740 touch screen with a few saved children, so «المزيد» is as long as in real use."""
        ctx = self._browser.new_context(service_workers="block", viewport={"width": 360, "height": 740},
                                        has_touch=True, is_mobile=True)
        ctx.route("**/*", self._block)
        self._contexts.append(ctx)
        p = self.open(ctx=ctx)
        for name in ("محفوظ أ", "محفوظ ب", "محفوظ ت"):
            self.child(p, name=name)
        return p

    def middle(self, p, selector):
        b = p.locator(selector).bounding_box()
        return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2

    def double_tap(self, p, x, y):
        p.touchscreen.tap(x, y)
        p.wait_for_timeout(130)
        p.touchscreen.tap(x, y)
        p.wait_for_timeout(200)

    def double_tap_the_tile_over(self, p, button):
        """In «المزيد», scroll the new-child tile to where the card will draw `button`, and tap it twice."""
        self.go(p, NEW)
        target = p.locator(button).bounding_box()
        self.go(p, "#/more")
        tile = "#view a[href='%s']" % NEW
        self.js(p, "y=>scrollBy(0,y)", self.middle(p, tile)[1] - (target["y"] + target["height"] / 2))
        x, y = self.middle(p, tile)
        self.assertTrue(target["y"] < y < target["y"] + target["height"], "the tile can't be put over the button")
        self.double_tap(p, x, y)

    def typed_and_left(self, p):
        self.go(p, NEW)
        self.first(p, cfDx="تشخيص الأول")

    def test_double_tap_on_the_tile_does_not_continue(self):
        p = self.touch()
        self.typed_and_left(p)
        self.double_tap_the_tile_over(p, ON)
        self.second_child_is_clean(p)

    def test_double_tap_on_the_tile_does_not_erase(self):
        p = self.touch()
        self.typed_and_left(p)
        self.double_tap_the_tile_over(p, FRESH)
        self.assertEqual((p.locator(CARD).count(), self.js(p, "ARST.ChildFile.drafts.has('new')")), (1, True))
        self.tap(p, FRESH)          # later it works
        self.assertEqual((p.input_value("#cfDx"), self.js(p, "ARST.ChildFile.drafts.has('new')")), ("", False))

    def test_double_tap_on_continue_does_not_erase(self):
        p = self.touch()
        self.typed_and_left(p)
        go = p.locator(ON).bounding_box()
        self.tap(p, ON)
        wipe = p.locator(".cf-draft [data-a=cfDrop]").bounding_box()
        x = (max(go["x"], wipe["x"]) + min(go["x"] + go["width"], wipe["x"] + wipe["width"])) / 2
        y = (max(go["y"], wipe["y"]) + min(go["y"] + go["height"], wipe["y"] + wipe["height"])) / 2
        for box in (go, wipe):
            self.assertTrue(box["x"] < x < box["x"] + box["width"] and box["y"] < y < box["y"] + box["height"],
                            "the two buttons don't overlap")
        self.away(p)
        self.settle(p)
        self.double_tap(p, x, y)
        self.assertEqual((p.locator(CARD).count(), p.input_value("#cfDx")), (0, "تشخيص الأول"))
        self.settle(p)
        p.touchscreen.tap(x, y)          # the same place, later
        p.wait_for_function("()=>!document.querySelector('.cf-draft')")
        self.assertEqual(p.input_value("#cfDx"), "")

    def test_erase_on_the_edit_form_waits_too(self):
        p = self.touch()
        form = "#/childform/edit/" + self.child(p, name="طفل أول")
        self.go(p, form)
        self.fill(p, cfDx="تشخيص")
        self.away(p, form)
        erase = ".cf-draft [data-a=cfDrop]"
        x, y = self.middle(p, erase)
        p.touchscreen.tap(x, y)
        p.wait_for_timeout(200)
        self.assertEqual((p.locator(erase).count(), p.input_value("#cfDx")), (1, "تشخيص"))
        self.settle(p)
        p.touchscreen.tap(x, y)
        p.wait_for_function("()=>!document.querySelector('.cf-draft')")
        self.assertEqual(p.input_value("#cfDx"), "")


if __name__ == "__main__":
    unittest.main()
