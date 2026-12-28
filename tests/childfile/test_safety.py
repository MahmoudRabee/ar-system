"""The new typed fields survive import, backup, older builds and a second tab, and never leave. Invented data only."""
import json

from base import AppTest, FULL, MARK

OLD = ".local/baseline.html"          # the release build from before the child file


class SafetyTest(AppTest):

    def test_import_never_touches_typed_fields(self):          # criterion 31
        p = self.open()
        cid = self.sample(p)
        self.put_file(p, cid, FULL)

        def newer(d):
            # A new id for the child, so the import also saves the child's record and not only the plan.
            d["items"][0]["child"]["aliases"] = ["alias-test"]
            a = d["items"][0]["plan"]
            a["goals"].insert(0, {"id": "sg0", "term": "short", "text": "هدف جديد"})
            a["assessment"]["referral"] = "سبب تاني"

        self.sample(p, newer)
        s = self.stored(p, cid)
        self.assertIn("alias-test", s["aliases"])
        self.assertEqual(s["file"], FULL)

    def test_backup_and_restore_keep_everything(self):          # criterion 32
        p = self.open()
        cid = self.sample(p)
        self.put_file(p, cid, FULL)
        body = self.js(p, "()=>ARST.Backup.fileBody()")
        for mode in ("merge", "replace"):
            q = self.open()
            self.js(q, "async([b,m])=>{const v=await ARST.Backup.preview(b,m);await ARST.Backup.restore(b,m,null,null,{preview:v})}",
                    [body, mode])
            self.assertEqual(self.stored(q, cid)["file"], FULL)
            self.assertEqual(self.js(q, "async id=>(await ARST.DB.getAll('audit')).some(a=>a.entityId===id&&a.p.after&&a.p.after.file)", cid),
                             True)

    def test_older_version_does_not_drop_the_fields(self):
        p = self.open()
        cid = self.child(p, name="طفل تجربة", file=FULL)
        old = self.open("#/childform/edit/" + cid, html=OLD, ctx=p.context)
        self.assertEqual(old.locator("#cfJoined").count(), 0, OLD + " is not the older build")
        old.fill("#cfName", "اسم تاني")
        old.click("[data-a=saveChild]")
        old.wait_for_function("()=>location.hash.startsWith('#/child/')")
        s = self.stored(old, cid)
        self.assertEqual((s["name"], s["file"]), ("اسم تاني", FULL))

    def test_second_tab_cannot_overwrite(self):
        a = self.open()
        cid = self.child(a, name="طفل تجربة")
        self.go(a, "#/childform/edit/" + cid)
        b = self.open("#/childform/edit/" + cid, ctx=a.context)
        b.fill("#cfDx", "من تبويب ب")
        b.click("[data-a=saveChild]")
        b.locator("#kf-who").wait_for()
        a.fill("#cfDx", "من تبويب أ")
        a.click("[data-a=saveChild]")
        a.get_by_text("البيانات اتعدلت في تبويب تاني").wait_for()
        self.assertEqual(self.stored(a, cid)["file"]["dx"]["v"], "من تبويب ب")
        self.assertEqual(a.input_value("#cfDx"), "من تبويب أ")

    def test_nothing_new_leaves_the_device(self):          # criterion 33
        p = self.open()
        cid = self.sample(p)
        self.put_file(p, cid, FULL)
        sid = self.session(p, cid)
        sent = self.js(p, "id=>ARST.Sync.payload(id)", sid)
        old = self.open(html=OLD, ctx=p.context)
        self.assertEqual(self.js(old, "id=>ARST.Sync.payload(id)", sid), sent)

        name = self.stored(p, cid)["name"]
        day = self.js(p, "()=>ARST.U.today()")
        out = {
            "sheet": sent,
            "export": self.js(p, "async id=>ARST.Exporter.json(await ARST.Repo.sessions({childId:id}))", cid),
            "report": self.js(p, "async id=>{await ARST.Reports.monthly(id,ARST.U.today().slice(0,7));return ARST.Reports.last.html}", cid),
            "csv": self.js(p, """async id=>{const ss=await ARST.Repo.sessions({childId:id});await ARST.Reports.prep(id);
                return ARST.Exporter.rows(ss)}""", cid),
            "goals report": self.js(p, "async id=>{await ARST.Reports.goals(id);return ARST.Reports.last.html}", cid),
            "master": self.js(p, "async id=>{const b=await ARST.MasterFile.build([id],'123456');"
                                 "return ARST.Importers.read(new File([JSON.stringify(b)],'m.arplan'),async()=>'123456')}", cid),
        }
        # An empty or wrong output must not pass the leak check.
        real = {"sheet": (sid, name, day), "export": (sid, name, day), "csv": (sid, name, day),
                "goals report": (name, "ملخص تقدم الأهداف"),
                "report": (name, self.js(p, "d=>ARST.U.fmtDate(d)", day)), "master": (cid, name)}
        # The joining date is the one value with no room for the mark. A page could show it formatted.
        joined = FULL["joined"]["v"]
        secrets = (MARK, joined, self.js(p, "d=>ARST.U.fmtDate(d)", joined))
        for key, o in out.items():
            text = json.dumps(o, ensure_ascii=False)
            for expected in real[key]:
                self.assertTrue(expected and expected in text, "%s does not hold %r" % (key, expected))
            for secret in secrets:
                self.assertFalse(secret in text, "%r leaked into the %s output" % (secret, key))
