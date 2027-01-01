"""Shared helpers for the child-file tests: one Chrome per class, a fresh offline profile per test.
Invented data only."""
import json
import os
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
URL = "https://childfile.test/"
RELEASE = "App2/source/dist/AR-Session-Tracker.html"
TRIAL = "App2/source/dist-trial/AR-Session-Tracker-TRIAL.html"
SAMPLE = ROOT / "tests/lab/data/samples/sample-from-AR-Assessment.arplan"
FONTS = {"fonts.googleapis.com", "fonts.gstatic.com"}   # the page already asks for these today
DRAWN = "const v=document.querySelector('#view');return !!(window.ARST&&v&&v.firstElementChild&&!v.hasAttribute('aria-busy'))"

MARK = "سرعلامة"
_AT = "2026-12-20T09:00:00.000Z"


def _field(v, by=None):
    return {"v": v, "src": "hand", "at": _AT, "by": by}


FULL = {
    "joined": _field("2026-01-10", {"id": "sp-test", "name": MARK}),   # a date has no room for the mark
    **{k: _field(MARK + " " + k) for k in ("dx", "ref", "n1", "n2", "n3", "note")},
    "scr": _field({"tv": True, "mob": True, "pc": False, "note": MARK + " scr"}),
}


class AppTest(unittest.TestCase):
    width = 360

    @classmethod
    def setUpClass(cls):
        cls._pw = sync_playwright().start()
        cls._browser = cls._pw.chromium.launch(channel="chrome", headless=True)

    @classmethod
    def tearDownClass(cls):
        cls._browser.close()
        cls._pw.stop()

    def setUp(self):
        self._contexts, self._errors, self._outgoing = [], [], []

    def tearDown(self):
        for ctx in self._contexts:
            ctx.close()
        self.assertEqual(self._errors, [], "page and console errors")
        self.assertEqual(self._outgoing, [], "outgoing requests")

    def _console(self, msg):
        """The app catches its own errors and only logs them. A blocked font is the one expected error."""
        url = msg.location.get("url", "")
        font = urlsplit(url).hostname in FONTS and msg.text.startswith("Failed to load resource")
        if msg.type == "error" and not font:
            self._errors.append("console: %s %s" % (msg.text, url))

    def _block(self, route):
        if urlsplit(route.request.url).hostname not in FONTS:
            self._outgoing.append(route.request.url)
        route.abort()

    def open(self, hash="#/", now=None, html=None, ctx=None, from_file=False):
        """A new page on the app. `ctx` shares another page's storage; `now` freezes the date.
        `from_file` opens the built file itself, as someone who downloaded it does."""
        app = ROOT / (html or os.environ.get("AR_APP") or RELEASE)
        body = app.read_bytes()
        address = app.as_uri() if from_file else URL
        if ctx is None:
            ctx = self._browser.new_context(service_workers="block", viewport={"width": self.width, "height": 800})
            ctx.route("**/*", self._block)
            self._contexts.append(ctx)
        page = ctx.new_page()
        page.set_default_timeout(10000)
        page.on("pageerror", lambda e: self._errors.append(str(e)))
        page.on("console", self._console)

        def serve(route):
            if route.request.url.split("#")[0] != address:
                self._block(route)
            elif from_file:
                route.continue_()
            else:
                route.fulfill(body=body, content_type="text/html; charset=utf-8")

        page.route("**/*", serve)   # per page: two pages of one profile can run different builds
        if now:
            page.clock.set_fixed_time(now)
        page.goto(address + hash)
        page.wait_for_function("()=>{%s}" % DRAWN)
        return page

    def phone(self, html=None):
        """A 360x740 page on the ordinary build, or on the build named."""
        self.assertTrue(html is None or (ROOT / html).is_file(),
                        "the trial copy isn't built. Run: AR_CHANNEL=trial .venv/Scripts/python App2/source/build.py")
        p = self.open(html=html)
        p.set_viewport_size({"width": 360, "height": 740})
        return p

    def settle(self, page):
        """The buttons that keep or drop unsaved text ignore a tap for 600 ms after they are drawn."""
        page.wait_for_timeout(650)

    def tap(self, page, selector):
        """Tap one of those buttons the way a person would: not the moment it appears."""
        page.wait_for_selector(selector)          # after an unlock it is drawn a moment later
        self.settle(page)
        page.click(selector)

    def js(self, page, code, arg=None):
        return page.evaluate(code, arg)

    def child(self, page, **fields):
        return self.js(page, """async f=>{const {Repo,U}=ARST;
            const c=Object.assign({id:'ch-'+U.uuid(),name:'',dob:'',sex:'',label:'',notes:'',photo:'',aliases:[]},f);
            return (await Repo.saveChild(c,{isNew:true})).id}""", fields)

    def sample(self, page, change=None):
        """Import the sample plan; a changed copy becomes the child's new active plan."""
        text, changed = SAMPLE.read_text(encoding="utf-8"), []
        if change:
            data = json.loads(text)
            change(data)
            changed = [i for i, (old, new) in enumerate(zip(json.loads(text)["items"], data["items"])) if old != new]
            data.pop("integrity", None)
            for item in data["items"]:
                item["plan"].pop("contentHash", None)
            text = json.dumps(data, ensure_ascii=False)
        return self.js(page, """async([t,changed])=>{const {Importers,ImportApply,Repo}=ARST;
            const res=await Importers.read(new File([t],'sample.arplan'));
            const rows=await ImportApply.analyze(res);
            if(changed.some(i=>rows[i].planState==='same'))throw new Error('sample: the app sees the changed plan as the same one, so nothing would be imported. '
              +'Its hash ignores assessment.referral and assessment.observations: also change a goal, an activity or assessment.results.');
            for(const r of rows)if(r.planState==='changed'||r.planState==='weaker'){r.planAction='activate';r.planTouched=true}
            await ImportApply.apply(rows,res);
            const id=Repo.findChild(res.items[0].child.id).id;
            if(Repo.activePlan.get(id).plan.contentHash!==rows[0].it.plan.contentHash)throw new Error('the sample plan is not the active one');
            return id}""", [text, changed])

    def session(self, page, child_id, **fields):
        return self.js(page, """async([childId,f])=>{const {Repo,U}=ARST,id='s-'+U.uuid();
            const s=Object.assign({id,childId,nonce:id,date:U.today(),attendance:'present',activities:[]},f);
            await Repo.saveSession(s,{isNew:true});return s.id}""", [child_id, fields])

    def stored(self, page, child_id):
        return self.js(page, "async id=>ARST.Codec.dec((await ARST.DB.get('children',id)).p)", child_id)

    def put_file(self, page, child_id, file):
        self.js(page, """async([id,file])=>{const c=ARST.Repo.children.get(id);
            await ARST.Repo.saveChild({...c,file},{expectRev:c._rev})}""", [child_id, file])

    def go(self, page, hash):
        """Open an address (or redraw the same one) and wait until the view is drawn."""
        self.js(page, """async h=>{const UI=ARST.UI;
            if(new URL(h,location.href).hash===location.hash)return UI.render();
            await new Promise((ok,no)=>{const own=UI.render;
              UI.render=function(){UI.render=own;return own.apply(UI).then(ok,no)};location.hash=h})}""", hash)

    def fill(self, page, **values):
        for box_id, value in values.items():
            box = page.locator("#" + box_id)
            shut = box.locator("xpath=ancestor::details[not(@open)]/summary")
            if shut.count():
                shut.click()
            kind = box.evaluate("e=>e.tagName==='SELECT'?'select':e.type")
            if kind == "select":
                box.select_option(value)
            elif kind == "checkbox":
                box.set_checked(value)
            else:
                box.fill(value)

    def save(self, page):
        page.click("[data-a=saveChild]")
        page.wait_for_function("()=>{if(!location.hash.startsWith('#/child/')||document.querySelector('#cfName'))return false;%s}" % DRAWN)
        return unquote(page.evaluate("location.hash").split("/")[2])

    def sections(self, page):
        return self.js(page, """()=>[...document.querySelectorAll('[id^="kf-"]')]
            .filter(e=>e.id!=='kf-new'&&!e.parentElement.closest('[id^="kf-"]')).map(e=>e.id)""")

    @staticmethod
    def hand(v, at=_AT):
        return {"v": v, "src": "hand", "at": at, "by": None}
