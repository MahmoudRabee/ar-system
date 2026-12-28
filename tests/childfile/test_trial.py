"""The trial copy, which has a brown bar stuck to the top of the screen. It always runs on the trial file. Invented data only."""
import unittest

from base import TRIAL, AppTest


class TrialTest(AppTest):
    def test_a_window_closes_from_its_cross(self):
        p = self.phone(TRIAL)
        self.go(p, "#/child/" + self.child(p, name="طفل تجربة"))
        p.click("[data-a=reportsMenu]")
        cross = p.locator("#modal [data-close]")
        box = cross.bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        self.assertEqual(self.js(p, "([x,y])=>document.elementFromPoint(x,y).outerHTML.slice(0,80)", [x, y]),
                         cross.evaluate("e=>e.outerHTML.slice(0,80)"), "what a finger on the × really touches")
        p.mouse.click(x, y)
        self.assertEqual(p.locator("#modal:visible").count(), 0)

    def test_the_bar_is_on_top_of_the_lock_screen(self):
        p = self.phone(TRIAL)
        self.js(p, "async()=>{await ARST.Sec.migrate({enabled:true,pass:'test-only-password'})}")
        self.js(p, "()=>{ARST.Idle.lockNow()}")          # not awaited: it waits for the password
        p.wait_for_selector("#lkIn")
        self.assertTrue(self.js(p, """()=>{const b=document.querySelector('.chan-banner'),r=b.getBoundingClientRect();
            return r.top===0&&document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===b}"""), "the bar is hidden by the lock")


if __name__ == "__main__":
    unittest.main()
