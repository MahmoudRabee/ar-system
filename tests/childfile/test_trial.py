"""The trial copy, which has a brown bar stuck to the top of the screen. It always runs on the trial file. Invented data only."""
import unittest

from base import ROOT, AppTest

TRIAL = "App2/source/dist-trial/AR-Session-Tracker-TRIAL.html"


class TrialTest(AppTest):
    def phone(self):
        self.assertTrue((ROOT / TRIAL).is_file(),
                        "the trial copy isn't built. Run: AR_CHANNEL=trial .venv/Scripts/python App2/source/build.py")
        p = self.open(html=TRIAL)
        p.set_viewport_size({"width": 360, "height": 740})
        return p

    def test_a_window_closes_from_its_cross(self):
        p = self.phone()
        self.go(p, "#/child/" + self.child(p, name="طفل تجربة"))
        p.click("[data-a=reportsMenu]")
        cross = p.locator("#modal [data-close]")
        box = cross.bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        self.assertEqual(self.js(p, "([x,y])=>document.elementFromPoint(x,y).outerHTML.slice(0,80)", [x, y]),
                         cross.evaluate("e=>e.outerHTML.slice(0,80)"), "what a finger on the × really touches")
        p.mouse.click(x, y)
        self.assertEqual(p.locator("#modal:visible").count(), 0)


if __name__ == "__main__":
    unittest.main()
