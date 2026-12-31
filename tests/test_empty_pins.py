"""Offline regression with synthetic CLI returns. Not a scored competition case."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "easyeda-schematic-review-skill" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import audit
import verify
import view


def save(path, obj):
    path.write_text(json.dumps(obj), encoding="utf8")


def component(ref, pins):
    return {"ref": ref, "id": "id-" + ref, "componentType": "part", "pins": pins}


class EmptyPins(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name).resolve()
        self.folder = self.root / "evidence" / "pages"
        self.folder.mkdir(parents=True)
        save(self.folder / "pages.json", {"pages": [
            {"uuid": "p", "name": "page", "parentSchematicUuid": "s"}]})
        self.rows = [component("X1", []), component("R1", [{"number": 1}]),
                     component("R2", [{"number": 1}])]
        self.net = ("PROTEL NETLIST 2.0\n[\nDESIGNATOR\nX1\n]\n"
                    "[\nDESIGNATOR\nR1\n]\n[\nDESIGNATOR\nR2\n]\n"
                    "(\nNET\nR1-1\nR2-1\n)\n")

    def read(self):
        save(self.folder / "sheet_1.json", {"target": "p", "actual": "p",
             "count": len(self.rows), "items": self.rows})
        return audit.facts(self.net.encode(), folder=self.folder)

    def test_visible_without_fictitious_pin(self):
        d = self.read()
        self.assertEqual(d["counts"]["empty_pins_review"], ["X1"])
        self.assertEqual(d["counts"]["pins"], 2)
        self.assertEqual(d["counts"]["nc"], 0)
        self.assertIn("待复核 X1", "\n".join(audit.table(d)))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            view.show(d, "inventory", [])
        self.assertIn("实例位号数 3", buf.getvalue())
        self.assertIn("空脚表待复核 X1", buf.getvalue())

    def test_reject_network_member_loss(self):
        self.rows[1]["pins"] = []
        with self.assertRaisesRegex(ValueError, "缺网表成员"):
            self.read()

    def test_empty_return_cannot_pass_even_with_clean_drc(self):
        obj = {"uuid": "p", "after": "p", "schematic": "s", "pageIds": ["p"],
               "rows": [], "strict": True, "strictBool": True, "stable": {"ok": True},
               "time": "2026-12-31T00:01:00Z", "netlist": self.net}
        path = self.root / "drc.json"
        save(path, obj)
        for expected in [True, False]:
            data = self.read()
            data["export_time"] = "2026-12-31T00:00:00Z"
            result = audit.drc(data, [path])
            self.assertTrue(result["linked"])
            self.assertEqual(result["needs_review"], expected)
            self.rows[0]["pins"] = [{"number": 1, "noConnected": True}]

    def test_reject_null_missing_and_wrong_type(self):
        for bad in [None, {}, ""]:
            self.rows[0]["pins"] = bad
            with self.assertRaisesRegex(ValueError, "缺脚数据"):
                self.read()
        del self.rows[0]["pins"]
        with self.assertRaisesRegex(ValueError, "缺脚数据"):
            self.read()

    def test_missing_instance_still_rejected(self):
        self.rows.pop(0)
        with self.assertRaisesRegex(ValueError, "不闭合"):
            self.read()

    def test_repeated_or_mixed_empty_instance_rejected(self):
        for pins in ([], [{"number": 2}]):
            extra = dict(component("X1", pins), id="other")
            self.rows.append(extra)
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, "其他实例冲突"):
                    self.read()
                self.rows.reverse()
            self.rows.pop()

    def test_identity_and_diff_cover_empty_instance(self):
        a = self.read()
        self.rows[0]["id"] = "different"
        b = self.read()
        self.assertNotEqual(a["snapshot"], b["snapshot"])
        self.assertIn("X1", audit.diff(a, b)["empty_pin_instances"])

    def test_ordinary_input_keeps_previous_snapshot_format(self):
        self.rows[0]["pins"] = [{"number": 1, "noConnected": True}]
        d = self.read()
        self.assertNotIn("empty_pins_review", d["counts"])
        self.assertEqual(d["identity"], {"pages": {"p": "page"}, "schematic": "s"})
        self.assertEqual(d["counts"]["nc"], 1)

    def test_final_keeps_warning_despite_matched_endpoints(self):
        d = self.read()
        ev = self.folder.parent
        save(ev / "summary.json", {"snapshot": d["snapshot"]})
        save(ev / "net.json", {"netlist": self.net})
        notes = self.root / "notes"
        notes.mkdir()
        (notes / "functional-notes.md").write_text("待查｜连接｜同网吗\n已核｜连接｜同网", encoding="utf8")
        (self.root / "report.md").write_text("实接`R1-1=R2-1`", encoding="utf8")
        save(self.root / "origin.json", {"index": str(self.root.parent / "original" / "index.eprj3")})
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(verify.run(self.root, False), 0)
            self.assertEqual(verify.run(self.root, True), 2)
        self.assertIn("需复查 X1", buf.getvalue())
        self.assertIn("明确同网对数 1", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
