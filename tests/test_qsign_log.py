"""Tests for unified DeepSuki-QSign console logging."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qsign_log  # noqa: E402


class QSignLogTests(unittest.TestCase):
    def test_format_lines_and_http_status_colors(self) -> None:
        plain = qsign_log.format_console_line("qsign", "ready", qsign_log.logging.INFO, False, "01:02:03")
        self.assertEqual(plain, "01:02:03 [qsign] ready")

        colored_worker = qsign_log.format_console_line("qsign_worker", "ready", qsign_log.logging.INFO, True, "01:02:03")
        self.assertIn("\x1b[1;35m[qsign_worker]\x1b[0m", colored_worker)

        self.assertIn("\x1b[32m200\x1b[0m", qsign_log.format_http_status("200", True))
        self.assertIn("\x1b[1;33m401\x1b[0m", qsign_log.format_http_status("401", True))
        self.assertIn("\x1b[1;31m500\x1b[0m", qsign_log.format_http_status("500", True))
        self.assertEqual(qsign_log.format_http_status("200", False), "200")

    def test_logger_splits_streams(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        logger = qsign_log.get_logger("test.qsign", tag="qsign", force_color=False)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            logger.info("listening")
            logger.success("verified")
            logger.error("mismatch")
        self.assertIn("[qsign] listening", out.getvalue())
        self.assertIn("[qsign] verified", out.getvalue())
        self.assertIn("[qsign] mismatch", err.getvalue())


if __name__ == "__main__":
    unittest.main()
