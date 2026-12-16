"""Offline regression tests. No WhatsApp account, real IDs or external network needed."""
import base64
import hashlib
import http.client
from http.server import HTTPServer
import sqlite3
import threading
import urllib.parse as url
import json
import unittest
from unittest.mock import Mock, mock_open, patch

import app

GROUP = "10001-10002@g.us"
PERSON = "10003@c.us"


class BridgeTests(unittest.TestCase):
    def setUp(self):
        flags = patch.multiple(app, ALL_CHATS=True, ALLOWED=["*"], SEND_CHATS=["*"],
                               SEND_ENABLED=True, SEND_NEW_CHATS=False,
                               waha=Mock(side_effect=AssertionError("unexpected network call")))
        flags.start()
        self.addCleanup(flags.stop)

    def test_scope(self):
        for chat in [GROUP, PERSON, "10004@g.us"]:
            self.assertTrue(app.chat_allowed(chat))
        for chat in ["status@broadcast", "10005@newsletter", "x@g.us", ""]:
            self.assertFalse(app.chat_allowed(chat))

    def test_participant(self):
        msg = {"from": GROUP, "participant": PERSON, "body": "test"}
        parsed = app.from_waha(msg)
        self.assertEqual((parsed["chat_id"], parsed["sender"]), (GROUP, PERSON))
        del msg["participant"]
        self.assertEqual(app.from_waha(msg)["sender"], "")

    @patch.object(app, "db")
    @patch.object(app, "waha_messages")
    def test_existing_dialog_only(self, history, db):
        db.return_value.execute.return_value.fetchone.return_value = None
        history.return_value = []
        self.assertFalse(app.send_allowed(GROUP))
        history.return_value = [{"body": "test"}]
        self.assertTrue(app.send_allowed(GROUP))
        app.SEND_ENABLED = False
        self.assertFalse(app.send_allowed(GROUP))

    def test_archived_scope(self):
        catalog = {"at": 1700000000, "chats": [
            {"id": GROUP, "archived": True}, {"id": PERSON, "archived": False},
            {"id": "status@broadcast", "archived": True}]}
        with patch("builtins.open", mock_open(read_data=json.dumps(catalog))):
            result = app.tool_call("whatsapp_recent_chats", {"scope": "archived"})
            self.assertEqual([c["id"] for c in result["structuredContent"]["chats"]], [GROUP])

    @patch.object(app, "waha_messages")
    def test_chat_pagination(self, history):
        history.return_value = [{"id": str(i), "from": GROUP, "participant": PERSON,
                                 "timestamp": 1700000000, "body": "test"} for i in range(2)]
        args = {"chatId": GROUP, "limit": 1, "offset": 3}
        data = app.tool_call("whatsapp_read_chat", args)["structuredContent"]
        history.assert_called_once_with(GROUP, 2, 3)
        self.assertEqual(len(data["messages"]), 1)
        self.assertEqual(data["nextOffset"], 4)

    def test_invalid_offset(self):
        for offset in (-1, True, 1.5, 10000001):
            with self.assertRaises(app.RpcError):
                app.history_offset({"offset": offset})


# Exercise the real HTTP handlers with an in-memory database and loopback only.
# These tests also run in the updater's network-isolated, read-only container.
class OAuthTests(unittest.TestCase):
    destinations = {
        "chatgpt": "https://chatgpt.com/connector_platform_oauth_redirect",
        "claude": "https://claude.ai/api/mcp/auth_callback",
        "gemini": "https://oauth-redirect.googleusercontent.com/r/mcp-example",
        "gemini-cli": "http://localhost:41322/oauth/callback",
        "custom": "https://client.example.org/oauth/return",
    }
    verifier = "x" * 64

    def setUp(self):
        db = sqlite3.connect(":memory:", isolation_level=None, check_same_thread=False)
        db.row_factory = sqlite3.Row
        db.executescript(app.SCHEMA)
        self.addCleanup(db.close)
        config = patch.multiple(
            app, db=lambda: db, log=lambda *args: None,
            OAUTH_CLIENTS={"chatgpt", "claude", "gemini", "gemini-cli"},
            CUSTOM_CALLBACKS={self.destinations["custom"]},
            OWNER_PASSWORD_SHA256=app.sha("sample-only"), SEND_ENABLED=False,
            ALLOWED=["synthetic:test"], ALL_CHATS=False,
            waha=Mock(side_effect=AssertionError("unexpected external call")))
        config.start()
        self.addCleanup(config.stop)
        app.ingest({"id": "test_message", "chat_id": "synthetic:test", "body": "Hello"})
        self.server = HTTPServer(("127.0.0.1", 0), app.H)
        self.addCleanup(self.server.server_close)
        worker = threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        self.addCleanup(worker.join, 2)
        self.addCleanup(self.server.shutdown)

    def call(self, path, body=None, token=None):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=4)
        headers = {}
        if token:
            headers["Authorization"] = "Bearer " + token
        if body is not None:
            form = path in ("/authorize", "/token")
            headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
            body = url.urlencode(body) if form else json.dumps(body)
        try:
            conn.request("GET" if body is None else "POST", path, body, headers)
            response = conn.getresponse()
            raw = response.read().decode()
            if response.status == 302:
                return response.status, response.getheader("Location")
            if response.getheader("Content-Type", "").startswith("application/json"):
                return response.status, json.loads(raw)
            return response.status, raw
        finally:
            conn.close()

    def register(self, uri):
        status, data = self.call("/register", {"redirect_uris": [uri]})
        self.assertEqual(status, 201)
        return data["client_id"]

    def grant(self, uri):
        client = self.register(uri)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(self.verifier.encode()).digest()).decode().rstrip("=")
        params = dict(client_id=client, redirect_uri=uri, response_type="code", state="abc",
                      code_challenge_method="S256", code_challenge=challenge, resource=app.RESOURCE)
        status, consent = self.call("/authorize?" + url.urlencode(params))
        self.assertEqual(status, 200)
        self.assertIn(uri, consent)
        self.assertIn("Sending is disabled", consent)
        status, location = self.call("/authorize", dict(params, password="sample-only"))
        self.assertEqual(status, 302)
        self.assertEqual(location.split("?")[0], uri)
        result = url.parse_qs(url.urlsplit(location).query)
        self.assertEqual(result["iss"], [app.PUBLIC_URL])
        self.assertEqual(result["state"], ["abc"])
        return dict(client_id=client, redirect_uri=uri, code=result["code"][0],
                    grant_type="authorization_code", code_verifier=self.verifier)

    def test_discovery(self):
        self.assertEqual(self.call("/mcp", {})[0], 401)
        self.assertEqual(self.call("/.well-known/oauth-protected-resource/mcp")[1]["resource"], app.RESOURCE)
        meta = self.call("/.well-known/oauth-authorization-server")[1]
        self.assertEqual(meta["registration_endpoint"], app.PUBLIC_URL + "/register")
        self.assertEqual(meta["code_challenge_methods_supported"], ["S256"])

    def test_client_flows(self):
        for name, uri in self.destinations.items():
            with self.subTest(client=name):
                grant = self.grant(uri)
                status, tokens = self.call("/token", grant)
                self.assertEqual(status, 200)
                self.assertEqual(self.call("/token", grant)[0], 400)
                token = tokens["access_token"]
                rpc = dict(jsonrpc="2.0", id=1, method="tools/list")
                self.assertEqual(len(self.call("/mcp", rpc, token)[1]["result"]["tools"]), 6)
                rpc.update(method="tools/call", params={"name": "whatsapp_read_chat",
                                                       "arguments": {"chatId": "synthetic:test"}})
                data = self.call("/mcp", rpc, token)[1]["result"]["structuredContent"]
                self.assertEqual(data["messages"][0]["text"], "Hello")
                refresh = dict(grant_type="refresh_token", client_id=grant["client_id"],
                               refresh_token=tokens["refresh_token"])
                status, fresh = self.call("/token", refresh)
                self.assertEqual(status, 200)
                self.assertNotEqual(tokens["refresh_token"], fresh["refresh_token"])
                self.assertEqual(self.call("/token", refresh)[0], 400)

    def test_callback_rules(self):
        for uri in ["https://chatgpt.com/connector/oauth/connector_123",
                    "https://oauth-redirect.googleusercontent.com/a/app-123"]:
            self.register(uri)
        for invalid in [[], {}, "string", [None], [["nested"]], ["https://other.example.org/cb"],
                        [self.destinations["chatgpt"], self.destinations["claude"]],
                        ["https://claude.ai/api/mcp/auth_callback?x=1"],
                        ["https://chatgpt.com/anything"], ["http://localhost:65536/oauth/callback"],
                        ["https://oauth-redirect.googleusercontent.com/r/../login"],
                        ["https://client.example.org/oauth/return/other"]]:
            self.assertEqual(self.call("/register", {"redirect_uris": invalid})[0], 400)
        with patch.object(app, "OAUTH_CLIENTS", {"chatgpt"}):
            self.assertEqual(self.call("/register", {"redirect_uris": [self.destinations["claude"]]})[0], 400)

    def test_exact_binding_and_pkce(self):
        for update in ({"redirect_uri": self.destinations["gemini"]}, {"code_verifier": "z"*64}):
            grant = self.grant(self.destinations["claude"])
            self.assertEqual(self.call("/token", dict(grant, **update))[0], 400)
        client = self.register(self.destinations["gemini-cli"])
        params = dict(client_id=client, redirect_uri="http://localhost:41323/oauth/callback")
        self.assertEqual(self.call("/authorize?" + url.urlencode(params))[0], 400)
