import io
import json
import os
from unittest.mock import MagicMock, patch
import subprocess
import unittest
import readiness

class ReadinessTests(unittest.TestCase):
    def test_bounded_response_and_fixed_proxy_free_transport(self):
        with patch("readiness.urllib.request.build_opener") as build:
            response = build.return_value.open.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b'{"version":"0.6.0"}'
            self.assertEqual(readiness.ollama_version(), {"status":"ok","version":"0.6.0"})
            self.assertEqual(build.call_args.args[0].proxies, {})
            self.assertIsInstance(build.call_args.args[1], readiness._NoRedirect)
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/version")
            self.assertEqual(request.get_method(), "GET")
            self.assertEqual(build.return_value.open.call_args.kwargs["timeout"], 3)
            self.assertEqual(response.read.call_args.args, (4097,))
            response.read.return_value = b"x"*4097
            self.assertEqual(readiness.ollama_version()["status"], "unexpected_response")
            response.read.return_value = b'{"version":"1","version":"2"}'
            self.assertEqual(readiness.ollama_version()["status"], "unexpected_response")
            response.read.return_value = rb'{"version":"\u0000bad"}'
            self.assertEqual(readiness.ollama_version()["status"], "unexpected_response")
            self.assertIsNone(readiness._NoRedirect().redirect_request(None,None,302,"",{}, "https://example.invalid"))

    @patch("readiness._get_json")
    def test_model_metadata_only_remote_marker(self, get):
        get.return_value = {"models":[
            {"name":"z:1","size":42,"remote_host":"https://private.example.invalid","digest":"private-digest"},
            {"model":"alpha:3b","size":1024,"details":{"private":"metadata"}}]}
        result = readiness.installed_models()
        self.assertEqual(result,{"status":"ok","models":[
            {"name":"alpha:3b","size_bytes":1024,"remote_marked":False},
            {"name":"z:1","size_bytes":42,"remote_marked":True}]})
        get.assert_called_once_with("ollama_models", 1024*1024)
        self.assertNotIn("private",str(result))

    @patch("readiness._get_json")
    def test_model_inventory_rejects_bad_or_excessive_rows(self,get):
        for models in (None,[{}],[{"name":"a","size":True}],[{"name":"a","size":-1}],
                       [{"name":"bad name","size":1}],[{"name":"a","size":1}]*2,
                       [{"name":"a","size":1}]*257):
            get.return_value={"models":models}
            self.assertEqual(readiness.installed_models(),{"status":"unexpected_response","models":[]})
        get.return_value={"models":[]}
        self.assertEqual(readiness.installed_models(),{"status":"ok","models":[]})
        get.side_effect=OSError()
        self.assertEqual(readiness.installed_models()["status"],"unavailable")

    @patch("readiness._get_json")
    def test_readiness_distinguishes_response_from_availability(self,get):
        get.return_value={"status":"ok"}
        self.assertEqual(readiness._health("n8n"),{"status":"ready"})
        get.assert_called_with("n8n",4096)
        get.return_value={"status":"error"}
        self.assertEqual(readiness._health("n8n"),{"status":"unexpected_response"})
        get.side_effect=OSError()
        self.assertEqual(readiness._health("alumicitadel"),{"status":"unavailable"})

    @patch.dict(os.environ,{"DOCKER_HOST":"tcp://external.invalid:2375","DOCKER_CONTEXT":"remote",
                           "DOCKER_AUTH_CONFIG":"private","HTTP_PROXY":"http://proxy.invalid"})
    @patch("readiness.shutil.which",return_value="docker")
    @patch("readiness.subprocess.run")
    def test_docker_uses_local_engine_only(self,run,which):
        run.return_value.stdout=b"linux\n"
        self.assertEqual(readiness.docker_readiness(),{"status":"ready","engine_os":"linux"})
        args=run.call_args.args[0]
        host="npipe:////./pipe/docker_engine" if os.name=="nt" else "unix:///var/run/docker.sock"
        self.assertEqual(args[1:2],["--config"])
        self.assertEqual(args[3:],["--host",host,"version","--format","{{.Server.Os}}"])
        self.assertEqual(run.call_args.kwargs["cwd"],args[2])
        self.assertFalse(run.call_args.kwargs["shell"])
        for key in ("DOCKER_HOST","DOCKER_CONTEXT","DOCKER_AUTH_CONFIG","HTTP_PROXY"):
            self.assertNotIn(key,run.call_args.kwargs["env"])
        run.return_value.stdout=b"windows"
        self.assertEqual(readiness.docker_readiness()["status"],"unsupported_engine")
        run.side_effect=subprocess.TimeoutExpired("docker",5)
        self.assertEqual(readiness.docker_readiness()["status"],"unavailable")

    @patch("readiness.shutil.which",return_value=None)
    @patch("readiness.subprocess.run")
    def test_docker_cli_missing_never_runs(self,run,which):
        self.assertEqual(readiness.docker_readiness(),{"status":"cli_unavailable"})
        run.assert_not_called()

    @patch("toolkit.readiness_report")
    @patch("toolkit.installed_models")
    def test_cli_opt_in(self,models,services):
        import toolkit
        from contextlib import redirect_stdout
        with patch("sys.argv",["toolkit.py","--json"]),redirect_stdout(io.StringIO()):
            toolkit.main()
        models.assert_not_called()
        services.assert_not_called()
        models.return_value={"status":"ok","models":[]}
        services.return_value={"docker":{"status":"ready"}}
        output=io.StringIO()
        with patch("sys.argv",["toolkit.py","--readiness","--models","--json"]),redirect_stdout(output):
            toolkit.main()
        self.assertEqual(json.loads(output.getvalue())["readiness"],services.return_value)
        self.assertEqual(json.loads(output.getvalue())["ollama_models"],models.return_value)

    @patch("gui.readiness_report")
    @patch("gui.installed_models")
    @patch("gui.vram_inventory",return_value={"status":"unavailable","gpus":[]})
    @patch("gui.hardware_inventory",return_value={"status":"unavailable"})
    @patch("gui.inventory",return_value={})
    def test_desktop_opt_in(self,inventory,hardware,vram,models,services):
        import gui
        self.assertNotIn("readiness",gui.collect())
        services.assert_not_called()
        models.assert_not_called()
        models.return_value={"status":"ok","models":[]}
        services.return_value={"docker":{"status":"ready"}}
        result=gui.collect(check_readiness=True,check_models=True)
        self.assertEqual(result["readiness"],services.return_value)
        self.assertEqual(result["ollama_models"],models.return_value)

    @patch("readiness._get_json")
    def test_known_cloud_tags_are_marked_even_without_remote_metadata(self,get):
        get.return_value={"models":[{"name":"nemotron-3-ultra:cloud","size":0},{"name":"other:120b-cloud","size":0}]}
        result=readiness.installed_models()
        self.assertEqual(result["status"],"ok")
        self.assertTrue(all(row["remote_marked"] for row in result["models"]))

    @patch("readiness._get_json")
    def test_broken_http_response_is_unavailable(self,get):
        import http.client
        for error in (http.client.IncompleteRead(b"x"),http.client.BadStatusLine("broken")):
            get.side_effect=error
            self.assertEqual(readiness.ollama_version(),{"status":"unavailable"})
            self.assertEqual(readiness.installed_models(),{"status":"unavailable","models":[]})
            self.assertEqual(readiness._health("n8n"),{"status":"unavailable"})
