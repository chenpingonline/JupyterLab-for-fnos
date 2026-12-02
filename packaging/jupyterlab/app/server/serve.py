"""Serve JupyterLab on the fnOS gateway socket."""
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

from jupyter_server.serverapp import ServerApp
from tornado.routing import Matcher, Rule
from tornado.web import ErrorHandler
from traitlets.config import Config

BASE = "/app/jupyterlab/"
DATA = Path(os.environ["TRIM_PKGVAR"])
TARGET = Path(os.environ["TRIM_APPDEST"])


class Denied(Matcher):
    """Run before all upstream handlers, including static and WebSocket routes."""

    def __init__(self):
        self.browser_origins = set()

    def browser_host(self, request):
        # fnOS may replace Host when forwarding to the Unix socket. A same-origin
        # asset fetch has browser-controlled Fetch Metadata and Referer headers.
        # Learn the external origin only from these authenticated subrequests.
        ref = urlsplit(request.headers.get("Referer", ""))
        if (request.headers.get("Sec-Fetch-Site") == "same-origin"
                and ref.scheme in ("http", "https") and ref.netloc
                and ref.path.startswith(BASE) and request.path.startswith(BASE)):
            self.browser_origins.add((ref.scheme.lower(), ref.netloc.lower()))
        origin = urlsplit(request.headers.get("Origin", ""))
        if (origin.scheme.lower(), origin.netloc.lower()) in self.browser_origins:
            request.headers["Host"] = origin.netloc.lower()
            request.host = origin.netloc.lower()

    def match(self, request):
        uid = request.headers.get("X-Trim-Userid", "")
        if request.headers.get("X-Trim-Isadmin") != "true" or not re.fullmatch(r"[0-9]+", uid):
            return {}
        # A single server belongs to the administrator who first opens it.
        owner_file = DATA / "owner"
        if not owner_file.exists():
            tmp = DATA / "owner.tmp"
            tmp.write_text(uid, encoding="ascii")
            tmp.replace(owner_file)
        if owner_file.read_text(encoding="ascii") != uid:
            return {}
        self.browser_host(request)
        return None


class GatewayServer(ServerApp):
    def init_webapp(self):
        super().init_webapp()
        self.web_app.default_router.rules.insert(0, Rule(Denied(), ErrorHandler, {"status_code": 403}))


if __name__ == "__main__":
    cfg = Config()
    cfg.ServerApp.base_url = BASE
    cfg.ServerApp.default_url = "/lab"
    cfg.ServerApp.root_dir = os.environ["NOTEBOOK_ROOT"]
    cfg.ServerApp.sock = str(TARGET / "app.sock")
    cfg.ServerApp.sock_mode = "0660"
    cfg.ServerApp.open_browser = False
    cfg.ServerApp.allow_remote_access = True
    cfg.ServerApp.terminals_enabled = False
    cfg.ServerApp.quit_button = False
    cfg.ServerApp.jpserver_extensions = {"jupyterlab": True}
    cfg.IdentityProvider.token = ""  # Denied authenticates every request at the Unix-socket boundary.
    GatewayServer.launch_instance(config=cfg)
