"""Records of a wrong shape, as an import or an older hand could leave them. Invented data only."""
import unittest
from urllib.parse import quote

from base import AppTest

AT = "2026-12-20T09:00:00.000Z"


def field(v):
    return {"v": v, "src": "hand", "at": AT, "by": None}


FILES = {
    "file null": None,
    "dx a string": {"dx": "تشخيص نصي"},
    "dx.v a number": {"dx": field(5)},
    "dx without v": {"dx": {"src": "hand", "at": AT}},
    "scr without v": {"scr": {"src": "hand", "at": AT}},
    "scr.v a string": {"scr": field("كلام")},
    "joined.v abc": {"joined": field("abc")},
    "joined.v day/month/year": {"joined": field("10/1/2026")},
    "joined.v no such day": {"joined": field("2026-02-31")},
    "joined without v": {"joined": {"src": "hand", "at": AT}},
}

# Elements that are on the page to hold something and hold nothing.
EMPTY = """()=>[...document.querySelectorAll('#kf h3,#kf dt,#kf dd,#kf li,#kf p,#kf b,#kf small,#kf [data-note]')]
    .filter(e=>!e.textContent.trim()).map(e=>e.outerHTML)"""


class OddRecordTest(AppTest):
    def opens(self, p, cid, where):
        self.go(p, "#/child/" + quote(cid, safe=""))
        self.assertEqual(p.locator("#kf-who").count(), 1, where)
        self.assertEqual(self.js(p, EMPTY), [], where)
        self.assertNotIn("[object", p.inner_text("#view"), where)

    def test_odd_file_shapes(self):
        p = self.open()
        for where, file in FILES.items():
            with self.subTest(where):
                cid = self.child(p, name="طفل تجربة " + where, dob="2020-03-05", file=file)
                self.assertEqual(self.stored(p, cid)["file"], file)          # the odd shape really is stored
                self.opens(p, cid, where)
                self.go(p, "#/childform/edit/" + cid)
                self.assertEqual(p.locator("#cfName").count(), 1, where)
                self.assertNotIn("[object", self.js(p, "()=>[...document.querySelectorAll('#cfCard input,#cfCard textarea')]"
                                                       ".map(e=>e.value).join()"), where)
                self.fill(p, cfName="اسم تاني " + where)
                self.save(p)
                self.assertEqual(self.stored(p, cid)["file"], file, where)

    def test_typing_replaces_a_value_that_cannot_be_read(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة", dob="2020-03-05", file={"dx": "تشخيص نصي", "scr": field("كلام"), "joined": field("abc")})
        self.go(p, "#/childform/edit/" + cid)
        self.fill(p, cfDx="تشخيص", cfScr="ساعة", cfJoined="2026-01-10")
        self.save(p)
        f = self.stored(p, cid)["file"]
        self.assertEqual((f["dx"]["v"], f["joined"]["v"], f["scr"]["v"]),
                         ("تشخيص", "2026-01-10", {"tv": False, "mob": False, "pc": False, "note": "ساعة"}))

    def test_odd_screen_note_is_not_shown_as_an_object(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة", dob="2020-03-05", file={"scr": field({"tv": True, "note": {"a": 1}})})
        self.opens(p, cid, "scr.v.note an object")
        self.go(p, "#/childform/edit/" + cid)
        self.assertEqual(p.input_value("#cfScr"), "")

    def test_odd_schedule_and_plan(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة", dob="2020-03-05", schedule={"days": 5, "time": "17:00"})
        self.opens(p, cid, "schedule.days a number")
        cid = self.child(p, name="تاني خالص", dob="2020-03-05")
        self.js(p, """async id=>{const {Repo,UTP}=ARST,plan=UTP.empty('sensory-integration',{id,name:'x'});delete plan.goals;
            await Repo.addPlanVersion(id,plan,{status:'active'})}""", cid)
        self.assertTrue(self.js(p, "id=>ARST.Repo.activePlan.get(id).plan.goals===undefined", cid))
        self.opens(p, cid, "plan without goals")
        self.assertIn("الخطة مفيهاش أهداف مكتوبة لسه.", p.inner_text("#kf-goals"))


if __name__ == "__main__":
    unittest.main()
