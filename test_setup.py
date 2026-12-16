import hashlib
from pathlib import Path
import tempfile
import unittest

from setup_env import make_config, save


class SetupTests(unittest.TestCase):
    def test_read_only(self):
        owner, config = make_config("MCP.EXAMPLE.ORG")
        self.assertEqual(config["PUBLIC_URL"], "https://mcp.example.org")
        self.assertEqual(config["OWNER_PASSWORD_SHA256"], hashlib.sha256(owner.encode()).hexdigest())
        key = config["WAHA_API_KEY"]
        self.assertEqual(config["WAHA_API_KEY_HASH"], "sha512:" + hashlib.sha512(key.encode()).hexdigest())
        self.assertEqual(config["ALLOWED_CHATS"], "synthetic:test")
        self.assertEqual(config["SEND_ENABLED"], "false")
        self.assertEqual(config["SEND_NEW_CHATS"], "false")
        self.assertNotIn(owner, config.values())
        self.assertNotEqual(owner, make_config("mcp.example.org")[0])

    def test_invalid_hosts(self):
        for host in ("", "mcp.example.com", "https://mcp.example.org", "host/name",
                     "host\nSEND_ENABLED=true", "127.0.0.1", "localhost", "a..org"):
            with self.assertRaises(ValueError):
                make_config(host)

    def test_private_and_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, ".env")
            save(path, {"PUBLIC_URL": "https://mcp.example.org"})
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                save(path, {"PUBLIC_URL": "changed"})
            self.assertEqual(path.read_text(), "PUBLIC_URL=https://mcp.example.org\n")
