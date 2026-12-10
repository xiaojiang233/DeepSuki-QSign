import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import prepare_windows
import qsign_server as server


class WindowsRuntimeGuardTests(unittest.TestCase):
    def test_main_uses_the_runtime_preparations_pin_and_rejects_wrong_bytes(self):
        expected = b"synthetic Windows wrapper fixture"
        pin = hashlib.sha256(expected).hexdigest()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            worker = root / "qsign_worker.exe"
            worker.touch()
            wrapper = root / "wrapper.node"
            for content, allowed in ((expected, True), (b"wrong wrapper", False)):
                with self.subTest(allowed=allowed):
                    wrapper.write_bytes(content)
                    windows_os = mock.Mock(wraps=os)
                    windows_os.name = "nt"
                    with (
                        mock.patch.dict(prepare_windows.REQUIRED, {
                            prepare_windows.WRAPPER_RELATIVE_PATH: pin,
                        }),
                        mock.patch.multiple(server, os=windows_os, BASE_DATA_DIR=str(root),
                                            QSIGN_WORKER=str(worker), WRAPPER_PATH=str(wrapper)),
                        mock.patch.object(server, "sys", argv=["qsign_server.py"]),
                        mock.patch.object(server.qsign_log, "init_console"),
                        mock.patch.object(server, "LOGGER"),
                        mock.patch.object(server, "signal"),
                        mock.patch.object(server, "POOL"),
                        mock.patch.object(server, "ThreadingHTTPServer") as http,
                    ):
                        self.assertEqual(server.main(), 0 if allowed else 1)
                        if allowed:
                            http.return_value.serve_forever.assert_called_once()
                        else:
                            http.assert_not_called()

    def test_missing_wrapper_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertFalse(prepare_windows.verify_wrapper(Path(temp) / "missing.node"))


if __name__ == "__main__":
    unittest.main()
