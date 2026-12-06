import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

SERVER = Path(__file__).resolve().parents[1] / "qsign_server.py"
spec = importlib.util.spec_from_file_location("qsign_linux_server_guard", SERVER)
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class LinuxRuntimeGuardTests(unittest.TestCase):
    def test_version_sha256_guard_accepts_only_pinned_wrapper(self):
        with tempfile.TemporaryDirectory() as temp:
            wrapper = Path(temp) / "wrapper.node"
            wrapper.write_bytes(b"3.2.36 synthetic wrapper")
            previous = server.LINUX_WRAPPER_SHA256
            try:
                server.LINUX_WRAPPER_SHA256 = hashlib.sha256(wrapper.read_bytes()).hexdigest()
                self.assertTrue(server.verify_linux_wrapper(str(wrapper)))
                wrapper.write_bytes(b"old 3.2.35 wrapper")
                self.assertFalse(server.verify_linux_wrapper(str(wrapper)))
            finally:
                server.LINUX_WRAPPER_SHA256 = previous

    def test_missing_wrapper_fails_closed(self):
        self.assertFalse(server.verify_linux_wrapper("missing-wrapper.node"))


if __name__ == "__main__":
    unittest.main()
