"""Offline checks for the stable-release installer."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from deploy import release as job


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        paths = {key: root / key for key in ("APP", "PENDING", "VERSION", "BACKUP")}
        override = patch.multiple(job, STATE=root, **paths)
        override.start()
        self.addCleanup(override.stop)
        job.APP.write_bytes(b"old")
        self.info = {"tag": "v1.1.0", "id": 2}
        self.old = {"tag": "v1.0.0", "id": 1}
        self.release = dict(tag_name="v1.1.0", id=2, published_at="2026-12-16",
                            draft=False, prerelease=False)

    def test_only_new_stable_releases(self):
        self.assertTrue(job.eligible(self.release, self.old))
        for change in (dict(draft=True), dict(prerelease=True), dict(id=1),
                       dict(tag_name="v0.9.9"), dict(tag_name="v1.0.0")):
            self.assertFalse(job.eligible(self.release | change, self.old))
        with self.assertRaises(ValueError):
            job.version("v1.2.0-rc.1")

    @patch.object(job, "restart")
    @patch.object(job, "healthy", return_value=True)
    def test_unchanged(self, health, restart):
        job.install(b"old", self.info)
        restart.assert_not_called()
        self.assertEqual(json.loads(job.VERSION.read_bytes()), self.info)

    @patch.object(job, "restart")
    @patch.object(job, "healthy", return_value=True)
    def test_changed(self, health, restart):
        job.install(b"new", self.info)
        restart.assert_called_once()
        self.assertEqual(job.APP.read_bytes(), b"new")
        self.assertEqual(job.BACKUP.read_bytes(), b"old")
        self.assertFalse(job.PENDING.exists())

    @patch.object(job, "restart", side_effect=[RuntimeError("unhealthy"), None])
    @patch.object(job, "healthy", return_value=True)
    def test_rollback(self, health, restart):
        with self.assertRaises(RuntimeError):
            job.install(b"broken", self.info)
        self.assertEqual(restart.call_count, 2)
        self.assertEqual(job.APP.read_bytes(), b"old")
        self.assertFalse(job.PENDING.exists())
        self.assertFalse(job.VERSION.exists())

    @patch.object(job, "restart")
    def test_interrupted_deploy(self, restart):
        job.PENDING.write_bytes(b"pending")
        job.BACKUP.write_bytes(b"previous")
        job.main()
        restart.assert_called_once()
        self.assertEqual(job.APP.read_bytes(), b"previous")
        self.assertFalse(job.PENDING.exists())

    @patch.object(job, "api", return_value={"id": -1})
    def test_repo_identity(self, api):
        api.side_effect = [self.release, {"id": -1}]
        with self.assertRaisesRegex(ValueError, "identity"):
            job.main()
