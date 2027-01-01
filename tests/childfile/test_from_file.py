"""The notice for someone who opened the app as a downloaded file and not from a link. Invented data only."""
import unittest

from base import AppTest

TEXT1 = "⚠️ البرنامج مفتوح من ملف. افتحه كل مرة من نفس الملف ومن نفس المكان، علشان ممكن اللي سجّلته ما يظهرش لو فتحته بطريقة تانية. وخد نسخة احتياطية بانتظام."


class FromFileTest(AppTest):
    def test_first_on_the_home_page(self):
        p = self.open(from_file=True)
        self.child(p, name="طفل تجربة"); self.go(p, "#/")
        strips = p.locator("#banner > .bn")
        self.assertEqual(strips.nth(0).text_content().strip(), TEXT1)
        self.assertEqual(strips.count(), 2, "the backup strip stays under it")
        self.assertEqual(strips.nth(0).locator("button").count(), 0)
        self.assertEqual(p.locator(".card.install").count(), 0)

    def test_shows_before_there_are_children_and_after_reopening(self):
        p = self.open(from_file=True)
        self.assertEqual(p.locator("#fromFile").count(), 1)
        q = self.open(from_file=True, ctx=p.context)
        self.assertEqual(q.locator("#fromFile").count(), 1)

    def test_only_on_the_home_page(self):
        p = self.open(from_file=True); cid = self.child(p, name="طفل تجربة")
        self.assertEqual(p.locator("#fromFile").count(), 1)
        for address in ("#/child/" + cid, "#/session/new/" + cid, "#/childform/new", "#/backup", "#/settings"):
            with self.subTest(address):
                self.go(p, address); self.assertEqual(p.locator("#fromFile").count(), 0)

    def test_a_link_is_as_before(self):
        p = self.open()
        self.assertEqual(p.locator("#fromFile").count(), 0)
        self.assertEqual(p.locator(".card.install").count(), 1)

    def test_what_counts_as_a_file(self):
        p = self.open()
        got = self.js(p, "()=>['http:','https:','file:','content:'].map(x=>ARST.UI.fromFile(x))")
        self.assertEqual(got, [False, False, True, True])

    def test_fits_a_narrow_phone(self):
        p = self.open(from_file=True); p.set_viewport_size({"width": 320, "height": 640})
        self.assertTrue(self.js(p, "()=>{const e=document.querySelector('#fromFile');return e.scrollWidth<=e.clientWidth&&document.documentElement.scrollWidth<=320}"))


if __name__ == "__main__":
    unittest.main()
