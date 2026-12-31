"""Check staging without exposing a private design or starting a model."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from prepare_pair import prepare, manifest, digest


class PairTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        root = Path(td.name).resolve()
        self.project = root / "测试 板"
        (self.project / "sch" / "main").mkdir(parents=True)
        (self.project / "sch" / "main" / "P1.esch2").write_bytes(b"example")
        self.index = self.project / "测试 板.eprj3"
        self.index.write_bytes(b"{}")
        self.target = root / "pair"

    def test_equal_inputs_unchanged_original_no_overwrite(self):
        before = manifest(self.project)
        fingerprint = prepare(self.index, self.target)
        record = json.loads((self.target / "operator.json").read_text(encoding="utf8"))
        a = manifest(self.target / "A")
        self.assertEqual(a, manifest(self.target / "B"))
        self.assertEqual(a, record["files"])
        self.assertEqual(fingerprint, digest(a))
        self.assertNotIn("operator.json", a)
        self.assertIn("PROMPT.txt", a)
        with self.assertRaises(FileExistsError):
            prepare(self.index, self.target)
        self.assertEqual(before, manifest(self.project))

    def test_refuse_extra_answer_file(self):
        (self.project / "report.md").write_bytes(b"example")
        with self.assertRaisesRegex(ValueError, "额外文件"):
            prepare(self.index, self.target)
        self.assertFalse(self.target.exists())

    def test_refuse_output_under_input(self):
        with self.assertRaisesRegex(ValueError, "输出必须"):
            prepare(self.index, self.project / "new")
