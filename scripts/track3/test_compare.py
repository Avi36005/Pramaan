"""Hand-written unit tests. None of these cases are Pramaan measurements."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree
from compare import evaluate, chart


class CompareTest(unittest.TestCase):
    def setUp(self):
        def row(i, **kw):
            return dict(id=str(i), task="payable_now", **kw)
        self.gold = [row(i,kind=kind,minor=v) for i,(kind,v) in enumerate([
            ("answerable",0),("answerable",100),("missing",None),("conflict",None),
            ("answerable",200),("answerable",100),("answerable",300)])]
        def pred(i,val):
            if isinstance(val,int):
                return row(i,status="accept",minor=val)
            return row(i,status=val,minor=None)
        self.models = {
          "B0":[pred(i,v) for i,v in enumerate([-70,90,12,"abstain",200,100,300])],
          "v4":[pred(i,v) for i,v in enumerate([0,"review","abstain","review",200,50,"review"])]}
        self.models["v4"][6]["error"] = "fixture timeout"

    def run_eval(self):
        return evaluate(self.gold,self.models,"v4",7)

    def test_counts_transitions_and_control(self):
        self.models["v4"].reverse()
        data=self.run_eval()
        d=data["systems"]["v4"]
        self.assertEqual((d["accepted"],d["wrong"],d["review"],d["abstain"]),(3,1,3,1))
        self.assertEqual(d["processing_errors_in_review"],1)
        self.assertEqual(d["accepted_accuracy"],2/3)
        self.assertEqual(d["review_share"],3/7)
        self.assertEqual(d["silent_error_share"],1/7)
        c=data["comparisons"]["B0"]
        m=c["from_rows_to_target_columns"]
        self.assertEqual(m["wrong"],dict(correct=1,wrong=0,review=1,abstain=1))
        self.assertEqual(m["correct"]["wrong"],1)
        self.assertEqual(c["expected_wrong_if_uniformly_subsampled_to_target_accept_count"],1.5)
        self.assertEqual(sum(sum(v.values()) for v in m.values()),7)
        ElementTree.fromstring(chart(data))

    def test_bad_inputs(self):
        for update in [dict(status="skip"),dict(minor=True),dict(minor=0.0),
                       dict(error="timeout"),dict(task="total"),dict(id="other"),dict(variant="changed")]:
            with self.subTest(update=update):
                self.setUp()
                self.models["B0"][0].update(update)
                with self.assertRaises(ValueError):
                    self.run_eval()
    def test_ids_and_counts(self):
        with self.assertRaises(ValueError):
            evaluate(self.gold,self.models,"v4",8)
        item=self.models["B0"].pop()
        with self.assertRaises(ValueError):
            self.run_eval()
        self.models["B0"].extend([item,item])
        with self.assertRaises(ValueError):
            self.run_eval()

    def test_all_abstained(self):
        for r in self.models["B0"]:
            r.update(status="abstain",minor=None)
        data=self.run_eval()
        self.assertIsNone(data["systems"]["B0"]["accepted_accuracy"])
        self.assertIsNone(data["comparisons"]["B0"]["expected_wrong_if_uniformly_subsampled_to_target_accept_count"])
        ElementTree.fromstring(chart(data))

    def test_cli_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            for key,rows in dict(self.models,gold=self.gold).items():
                (Path(root)/key).write_text("\n".join(json.dumps(r) for r in rows),encoding="utf-8")
            cmd=[sys.executable,str(Path(__file__).resolve().with_name("compare.py")),"--gold","gold",
                 "--system","B0=B0","--system","v4=v4","--expected","7","--out","test-output"]
            run=subprocess.run(cmd,cwd=root,capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(run.stdout),self.run_eval())
            self.assertEqual(json.loads((Path(root)/"test-output/report.json").read_text()),self.run_eval())
            ElementTree.parse(Path(root)/"test-output/tradeoff.svg")
            self.assertNotEqual(subprocess.run(cmd,cwd=root,capture_output=True).returncode,0)


if __name__ == "__main__":
    unittest.main()
