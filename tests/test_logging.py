"""Test: die Logdatei wird neu angelegt, wenn der LoxBerry sie löscht oder ersetzt.

Braucht paho-mqtt (die Bridge importiert es); wird übersprungen, wenn es fehlt. In der CI installiert.
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "plugin", "bin"))

try:
    from abholtermine_bridge import ReopeningRotatingFileHandler  # noqa: E402
except ImportError as exc:  # paho-mqtt fehlt lokal
    raise unittest.SkipTest(f"Bridge nicht importierbar: {exc}")


class ReopeningHandlerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "plugin", "abholtermine.log")
        os.makedirs(os.path.dirname(self.path))
        self.handler = ReopeningRotatingFileHandler(self.path, maxBytes=1_000_000, backupCount=1, encoding="utf-8")
        self.log = logging.getLogger("test_reopen")
        self.log.handlers[:] = [self.handler]
        self.log.setLevel(logging.INFO)
        self.log.propagate = False

    def tearDown(self):
        self.handler.close()
        self.tmp.cleanup()

    def read(self):
        with open(self.path, encoding="utf-8") as fh:
            return fh.read()

    def test_file_deleted(self):
        self.log.info("vorher")
        os.remove(self.path)
        self.log.info("nachher")
        self.assertEqual(self.read().strip(), "nachher")

    def test_directory_deleted(self):
        self.log.info("vorher")
        os.remove(self.path)
        os.rmdir(os.path.dirname(self.path))
        self.log.info("nachher")
        self.assertEqual(self.read().strip(), "nachher")

    def test_file_replaced(self):
        self.log.info("vorher")
        os.replace(self.path, self.path + ".alt")
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("neu\n")
        self.log.info("nachher")
        self.assertEqual(self.read().split(), ["neu", "nachher"])


if __name__ == "__main__":
    unittest.main()
