import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import prepare_windows as runtime


class RuntimePreparationTests(unittest.TestCase):
    def test_rejects_wrong_installer_before_extraction(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            installer = root / "wrong.exe"
            installer.write_bytes(b"not the official installer")
            with mock.patch.object(runtime.subprocess, "run") as run:
                with self.assertRaisesRegex(RuntimeError, "SHA-256"):
                    runtime.prepare(root / "runtime", installer)
            run.assert_not_called()
            self.assertFalse((root / "runtime" / runtime.VERSION).exists())

    def test_existing_runtime_must_pass_all_pinned_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / runtime.VERSION
            target.mkdir()
            (target / "fixture").write_bytes(b"verified")
            fixture = {"fixture": hashlib.sha256(b"verified").hexdigest()}
            with mock.patch.object(runtime, "REQUIRED", fixture):
                self.assertTrue(runtime.valid_runtime(target))
                (target / "fixture").write_bytes(b"tampered")
                with self.assertRaisesRegex(RuntimeError, "校验失败"):
                    runtime.prepare(root)
                self.assertEqual((target / "fixture").read_bytes(), b"tampered")


if __name__ == "__main__":
    unittest.main()
