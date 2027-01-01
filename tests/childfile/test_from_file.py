"""The notice for someone who opened the app as a downloaded file and not from a link. Invented data only."""
import unittest

from base import AppTest
from test_screens import BACKGROUND

TEXT1 = "⚠️ البرنامج مفتوح من ملف. افتحه كل مرة من نفس الملف ومن نفس المكان، علشان ممكن اللي سجّلته ما يظهرش لو فتحته بطريقة تانية. وخد نسخة احتياطية بانتظام."
# The strips and what is in them, if wider than their own box or past either side of the screen.
# An inline element has no width of its own to compare (clientWidth 0).
CUT = """()=>[...document.querySelectorAll('#banner .bn, #banner .bn *')].filter(e=>{const r=e.getBoundingClientRect();
    return (e.clientWidth&&e.scrollWidth>e.clientWidth)||r.left<-.5||r.right>innerWidth+.5}).map(e=>e.outerHTML.slice(0,80))"""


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
        self.assertEqual(p.locator(".card.install").count(), 0)
        ctx = p.context
        p.close()
        q = self.open(from_file=True, ctx=ctx)
        self.assertEqual(q.locator("#fromFile").count(), 1)
        self.assertEqual(q.locator(".card.install").count(), 0)

    def test_an_unknown_address_shows_the_home_page_with_the_notice(self):
        p = self.open("#/nosuch", from_file=True)
        self.assertEqual(p.locator("#fromFile").count(), 1)
        self.assertEqual(p.locator(".card.install").count(), 0)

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
        self.child(p, name="طفل تجربة"); self.go(p, "#/")
        self.assertEqual(p.locator("#fromFile").count(), 1)
        self.assertEqual(p.locator("#banner > .bn button").count(), 1, "the backup strip and its button")
        for theme in ("light", "dark"):
            with self.subTest(theme):
                p.emulate_media(color_scheme=theme)
                self.assertEqual(self.js(p, "getComputedStyle(document.body).backgroundColor"), BACKGROUND[theme])
                self.assertLessEqual(self.js(p, "document.documentElement.scrollWidth"), 320)
                self.assertEqual(self.js(p, CUT), [])


if __name__ == "__main__":
    unittest.main()
