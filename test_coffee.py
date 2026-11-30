import unittest
import io, json, os, pathlib, tempfile
from contextlib import redirect_stdout
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import run_coffee as m
class CoffeeLabTests(unittest.TestCase):
 def test_grounded_functions(self):
  source="func _threats(dt):\n pass\nfunc path(a,b):\n pass\n"
  v=m.source_checks("In _threats() path() returns [] on blocked goal >35; assert regression",source)
  self.assertTrue(v["correct_root_functions"])
  self.assertEqual(v["cited_unknown_functions"],[])
 def test_flags_unknown_method(self):
  source="func path(a,b):\n pass\n"
  v=m.source_checks("Call _tick() and path() for regression",source)
  self.assertIn("_tick",v["cited_unknown_functions"])
 def test_three_calls_both_conditions(self):
  source="func _threats(dt):\n pass\nfunc path(a,b):\n pass\n"
  task="diagnose"
  with patch.object(m,"call",return_value=("In _threats() path() returns empty route when blocked and distance 35. test assert",{"totalTokenCount":10})) as mocked:
   for condition in ("control","coffee"):
    result=m.trial(condition,task,"dummy",source,1)
    self.assertEqual(len(result["transcript"]),3)
    self.assertEqual(result["total_tokens"],30)
   self.assertEqual(mocked.call_count,6)
 def test_bounded_pairs(self):
  self.assertTrue(1<=m.PAIRS<=5)

class RunIsolationTests(unittest.TestCase):
 def setUp(self):
  # Retain offline evidence; never clean up pre-existing results.
  pathlib.Path("results").mkdir(exist_ok=True)
  self.root=pathlib.Path(tempfile.mkdtemp(prefix="offline-tests-",dir="results")).resolve()
  for patcher in (
   patch.object(m,"OUT",self.root),
   patch.object(m,"PAIRS",1),
   patch.dict(os.environ,{"GEMINI_API_KEY":"offline-dummy","GITHUB_OUTPUT":""}),
   patch.object(m,"fetch_source",return_value=("func path(a,b):\n pass\n","offline-sha")),
   patch.object(m,"call",return_value=("Offline answer café",{"totalTokenCount":10})),
   patch.object(m.urllib.request,"urlopen",side_effect=AssertionError("Network forbidden")),
  ):
   patcher.start()
   self.addCleanup(patcher.stop)
 def manifest(self,out):
  return json.loads((out/"manifest.json").read_text(encoding="utf-8"))
 def test_repeated_runs_preserve_legacy_and_larger_run(self):
  legacy=self.root/"trial-99.json"
  legacy.write_bytes(b"old result")
  (self.root/"manifest.json").write_bytes(b"old manifest")
  with patch.object(m,"PAIRS",3):
   first=m.main()
  before={p.name:p.read_bytes() for p in first.iterdir()}
  output=self.root/"step-output.txt"
  stdout=io.StringIO()
  with patch.dict(os.environ,{"GITHUB_OUTPUT":str(output)}), redirect_stdout(stdout):
   second=m.main()
  self.assertNotEqual(first,second)
  self.assertEqual(before,{p.name:p.read_bytes() for p in first.iterdir()})
  self.assertEqual(legacy.read_bytes(),b"old result")
  self.assertEqual((self.root/"manifest.json").read_bytes(),b"old manifest")
  self.assertEqual(len(list(second.glob("trial-*.json"))),2)
  manifest=self.manifest(second)
  self.assertEqual(manifest["status"],"completed")
  self.assertEqual(manifest["run_dir"],str(second))
  self.assertIn(str(second),stdout.getvalue())
  self.assertEqual(output.read_text(encoding="utf-8"),f"run_dir={second}\n")
  for item in manifest["trials"]:
   trial=json.loads((second/item["file"]).read_text(encoding="utf-8"))
   self.assertEqual(trial["final"],"Offline answer café")
   self.assertEqual(len(trial["transcript"]),3)
   self.assertEqual(trial["total_tokens"],30)
 def test_partial_and_source_failures_remain_separate_from_retry(self):
  with patch.object(m,"call",side_effect=[("ok",{})]*3+[RuntimeError("offline failure")]):
   with self.assertRaisesRegex(RuntimeError,"offline failure"):
    m.main()
  failed=next(self.root.glob("run-*"))
  before={p.name:p.read_bytes() for p in failed.iterdir()}
  self.assertEqual(self.manifest(failed)["status"],"failed")
  self.assertEqual(len(self.manifest(failed)["trials"]),1)
  with patch.object(m,"fetch_source",side_effect=ValueError("offline source failure")):
   with self.assertRaises(ValueError):
    m.main()
  successful=m.main()
  self.assertEqual(self.manifest(successful)["status"],"completed")
  self.assertEqual(before,{p.name:p.read_bytes() for p in failed.iterdir()})
  runs=list(self.root.glob("run-*"))
  self.assertEqual(len(runs),3)
  source_failed=next(p for p in runs if p not in (failed,successful))
  self.assertEqual(self.manifest(source_failed)["status"],"failed")
  self.assertEqual(self.manifest(source_failed)["trials"],[])
 def test_concurrent_invocations_have_independent_outputs(self):
  with ThreadPoolExecutor(max_workers=2) as pool:
   runs=list(pool.map(lambda _:m.main(),range(2)))
  self.assertEqual(len(set(runs)),2)
  for out in runs:
   manifest=self.manifest(out)
   self.assertEqual(manifest["status"],"completed")
   self.assertEqual({p.name for p in out.iterdir()},
                    {"manifest.json"}|{t["file"] for t in manifest["trials"]})
if __name__=="__main__": unittest.main()
