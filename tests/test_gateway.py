"""Run under Python 3.12 with the service dependencies installed."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tornado.httputil import HTTPHeaders, HTTPServerRequest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging/jupyterlab/app/server"))
with patch.dict(os.environ, TRIM_APPDEST="/tmp/jupyterlab-target", TRIM_PKGVAR="/tmp/jupyterlab-data"):
    import serve


class GatewayTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.enterContext(patch.object(serve, "DATA", Path(directory.name)))
        self.guard = serve.Denied()

    def request(self, **headers):
        return HTTPServerRequest(method="GET", uri="/app/jupyterlab/lab",
                                 headers=HTTPHeaders({"Host": "nas-internal", "X-Trim-Userid": "1000",
                                                      "X-Trim-Isadmin": "true", **headers}))

    def test_instance_binds_only_to_first_admin(self):
        self.assertEqual(self.guard.match(self.request(**{"X-Trim-Isadmin": "false"})), {})
        self.assertFalse((serve.DATA / "owner").exists())
        self.assertIsNone(self.guard.match(self.request()))
        self.assertEqual(self.guard.match(self.request(**{"X-Trim-Userid": "1001"})), {})

    def test_external_host_requires_same_origin_subrequest(self):
        origin = "https://nas.example.test:5667"
        headers = {"Referer": origin + "/app/jupyterlab/lab", "Sec-Fetch-Site": "cross-site"}
        self.guard.match(self.request(**headers))
        post = self.request(Origin=origin)
        self.guard.match(post)
        self.assertEqual(post.headers["Host"], "nas-internal")
        headers["Sec-Fetch-Site"] = "same-origin"
        self.guard.match(self.request(**headers))
        self.guard.match(post)
        self.assertEqual(post.headers["Host"], "nas.example.test:5667")
