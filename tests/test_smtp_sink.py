"""Máy chủ SMTP giả chỉ xác nhận thư có dấu kết thúc DATA."""

import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from smtp_sink import Session


class Stream(io.BytesIO):
    ended = False

    def readline(self, *args):
        if self.ended:
            raise AssertionError("đọc lại sau EOF")
        line = super().readline(*args)
        self.ended = not line
        return line


class SmtpSinkTest(unittest.TestCase):
    def deliver(self, data):
        session = object.__new__(Session)
        session.rfile = Stream(b"DATA\r\n" + data)
        session.wfile = io.BytesIO()
        session.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        session.handle()
        return session.wfile.getvalue(), list(session.folder.iterdir())

    def test_disconnect(self):
        for fragment in (b"", b"To: a\r\n", b"\r\npartial\r\n.", b"..\r\n"):
            with self.subTest(fragment=fragment):
                reply, files = self.deliver(fragment)
                self.assertEqual(files, [])
                self.assertEqual(reply, b"220 sink\r\n354 end with dot\r\n")

    def test_complete(self):
        reply, files = self.deliver(b"Subject: hi\r\n\r\n..body\r\n.\r\nQUIT\r\n")
        self.assertTrue(reply.endswith(b"250 ok\r\n221 bye\r\n"))
        self.assertEqual([file.suffix for file in files], [".txt"])
        self.assertTrue(files[0].read_text().endswith("\n.body\n"))
