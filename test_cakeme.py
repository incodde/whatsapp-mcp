"""Offline regression tests. No WhatsApp account, real IDs or network needed."""
import json
import unittest
from unittest.mock import Mock, mock_open, patch

import app

GROUP = "10001-10002@g.us"
PERSON = "10003@c.us"


class CakeMeTests(unittest.TestCase):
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
