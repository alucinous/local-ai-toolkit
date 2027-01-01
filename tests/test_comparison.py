import copy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
from comparison import compare_reports
import toolkit

class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.before, self.after = (Path(self.folder.name)/name for name in ("before.json","after.json"))
        self.base = {"os":"Windows","architecture":"AMD64","python_version":"3.10.0","disk_free_bytes":100,
                     "tools":{name:False for name in toolkit.TOOLS}}
        self.base["readiness"]={name:{"status":"unavailable"} for name in ("ollama","docker","n8n","alumicitadel")}
        self.base["ollama_models"]={"status":"ok","models":[
            {"name":"local:3b","size_bytes":50,"remote_marked":False},
            {"name":"old:1b","size_bytes":10,"remote_marked":False}]}
        self.base["hardware"]={"status":"ok","ram_bytes":1000}

    def write(self, a, b):
        self.before.write_text(json.dumps(a), encoding="utf-8")
        self.after.write_text(json.dumps(b), encoding="utf-8")

    def test_known_changes_and_no_secret_echo(self):
        after=copy.deepcopy(self.base)
        after["disk_free_bytes"]=80
        after["tools"]["docker"]=True
        after["python_version"]="3.12.0"
        after["hardware"]["ram_bytes"]=2000
        after["readiness"]["docker"]={"status":"ready","engine_os":"linux","url":"SECRET"}
        after["ollama_models"]["models"]=[
            {"name":"local:3b","size_bytes":60,"remote_marked":True,"remote_host":"SECRET"},
            {"name":"new:3b","size_bytes":20,"remote_marked":False}]
        after["credentials"]="SECRET"
        self.write(self.base,after)
        result=compare_reports(self.before,self.after)
        self.assertEqual(result["disk_free_delta_bytes"],-20)
        self.assertEqual(result["ram_delta_bytes"],1000)
        self.assertEqual(result["tool_changes"],{"docker":{"before":False,"after":True}})
        self.assertEqual(result["readiness"]["changes"]["docker"]["after"],{"status":"ready","engine_os":"linux"})
        change=result["models"]["changes"]
        self.assertEqual(change["added"],["new:3b"])
        self.assertEqual(change["removed"],["old:1b"])
        self.assertTrue(change["modified"]["local:3b"]["after"]["remote_marked"])
        self.assertNotIn("SECRET",str(result))

    def test_missing_or_unavailable_is_not_removal(self):
        after=copy.deepcopy(self.base)
        del after["readiness"]
        del after["hardware"]
        after["ollama_models"]={"status":"unavailable","models":[]}
        self.write(self.base,after)
        result=compare_reports(self.before,self.after)
        self.assertIsNone(result["ram_delta_bytes"])
        self.assertEqual(result["readiness"]["after"],"not collected")
        self.assertIsNone(result["readiness"]["changes"])
        self.assertIsNone(result["models"]["changes"])

    def test_legacy_reports(self):
        base={k:v for k,v in self.base.items() if k not in ("readiness","ollama_models","hardware")}
        self.write(base,base)
        result=compare_reports(self.before,self.after)
        self.assertEqual(result["models"]["before"],"not collected")
        self.assertFalse(result["tool_changes"])

    def test_invalid_or_oversize(self):
        self.write(self.base,self.base)
        for raw in ('{"tools":{},"tools":{}}','{"disk_free_bytes":NaN}','x'*(2*1024*1024+1)):
            with self.subTest(size=len(raw)):
                self.after.write_text(raw,encoding="utf-8")
                with self.assertRaises(ValueError):
                    compare_reports(self.before,self.after)
        bad=copy.deepcopy(self.base);bad["tools"]["docker"]=1
        self.write(self.base,bad)
        with self.assertRaises(ValueError):
            compare_reports(self.before,self.after)

    @patch("toolkit.inventory")
    @patch("toolkit.readiness_report")
    @patch("toolkit.installed_models")
    def test_cli_has_no_live_probes_or_overwrite(self, models, readiness, inventory):
        self.write(self.base,self.base)
        dest=Path(self.folder.name)/"comparison.json"
        args=["toolkit.py","--compare",str(self.before),str(self.after),"--json","--output",str(dest)]
        with patch("sys.argv",args),redirect_stdout(io.StringIO()) as out:
            toolkit.main()
        self.assertEqual(json.loads(out.getvalue()),json.loads(dest.read_text()))
        for cmd in (args,args+["--models"]):
            with patch("sys.argv",cmd),redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
                toolkit.main()
        inventory.assert_not_called()
        readiness.assert_not_called()
        models.assert_not_called()
