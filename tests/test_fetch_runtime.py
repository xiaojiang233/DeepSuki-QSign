import hashlib
import importlib.util
import io
import os
from pathlib import Path
import tempfile
from unittest import mock
import unittest
import urllib.error

FETCHER = Path(__file__).resolve().parents[1] / "fetch_runtime.py"
spec = importlib.util.spec_from_file_location("qsign_linux_fetch_runtime", FETCHER)
fetcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetcher)


class LinuxRuntimeFetchTests(unittest.TestCase):
    def test_official_download_is_tried_first(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "runtime.deb"
            with mock.patch.object(fetcher.urllib.request, "urlopen", return_value=io.BytesIO(b"deb")) as urlopen:
                fetcher.download_runtime_deb(target)
            self.assertEqual(target.read_bytes(), b"deb")
            self.assertEqual(urlopen.call_args.args[0], fetcher.URL)

    def test_tencent_403_falls_back_to_unofficial_mirror(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "runtime.deb"
            denied = urllib.error.HTTPError(fetcher.URL, 403, "Forbidden", {}, None)
            with mock.patch.object(fetcher.urllib.request, "urlopen",
                                   side_effect=[denied, io.BytesIO(b"mirror deb")]) as urlopen:
                with mock.patch("sys.stdout", new_callable=io.StringIO) as output:
                    fetcher.download_runtime_deb(target)
            self.assertEqual(target.read_bytes(), b"mirror deb")
            self.assertEqual([call.args[0] for call in urlopen.call_args_list], [fetcher.URL, fetcher.MIRROR_URL])
            self.assertIn("falling back to QQ-Releases unofficial mirror", output.getvalue())
            self.assertIn("not Tencent-issued", output.getvalue())

    def test_tencent_timeout_falls_back_to_unofficial_mirror(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "runtime.deb"
            with mock.patch.object(fetcher.urllib.request, "urlopen",
                                   side_effect=[TimeoutError("CDN timeout"), io.BytesIO(b"mirror deb")]) as urlopen:
                fetcher.download_runtime_deb(target)
            self.assertEqual(target.read_bytes(), b"mirror deb")
            self.assertEqual([call.args[0] for call in urlopen.call_args_list], [fetcher.URL, fetcher.MIRROR_URL])

    def test_downloaded_deb_hash_mismatch_stops_before_extraction(self):
        with tempfile.TemporaryDirectory() as temp:
            previous_dir, previous_argv = fetcher.RUNTIME_DIR, os.sys.argv
            fetcher.RUNTIME_DIR = Path(temp) / "app" / fetcher.VERSION
            try:
                os.sys.argv = [str(FETCHER)]
                with mock.patch.object(fetcher.os, "uname", return_value=mock.Mock(machine="x86_64"), create=True), \
                     mock.patch.object(fetcher.shutil, "which", return_value="/usr/bin/dpkg-deb"), \
                     mock.patch.object(fetcher.urllib.request, "urlopen", return_value=io.BytesIO(b"bad deb")), \
                     mock.patch.object(fetcher.subprocess, "run") as run, \
                     self.assertRaisesRegex(SystemExit, "DEB SHA-256 mismatch"):
                    fetcher.main()
                run.assert_not_called()
                self.assertFalse(fetcher.RUNTIME_DIR.exists())
            finally:
                fetcher.RUNTIME_DIR, os.sys.argv = previous_dir, previous_argv

    def test_install_uses_version_directory_and_keeps_legacy_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            legacy = root / "app" / "wrapper.node"
            legacy.parent.mkdir()
            legacy.write_bytes(b"legacy runtime sentinel")
            deb = root / "runtime.deb"
            deb.write_bytes(b"synthetic package")
            payloads = {
                "wrapper.node": b"new wrapper fixture",
                "sharp-lib/libvips-cpp.so.42": b"new libvips fixture",
            }
            previous_dir, previous_files = fetcher.RUNTIME_DIR, fetcher.FILES
            previous_hash, previous_argv = fetcher.DEB_SHA256, os.sys.argv
            fetcher.RUNTIME_DIR = root / "app" / fetcher.VERSION
            fetcher.FILES = {name: hashlib.sha256(data).hexdigest() for name, data in payloads.items()}
            fetcher.DEB_SHA256 = hashlib.sha256(deb.read_bytes()).hexdigest()

            def fake_extract(command, check):
                self.assertTrue(check)
                extracted_app = Path(command[3]) / "opt/QQ/resources/app"
                for name, data in payloads.items():
                    path = extracted_app / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)

            try:
                os.sys.argv = [str(FETCHER), "--deb", str(deb)]
                with mock.patch.object(fetcher.os, "uname", return_value=mock.Mock(machine="x86_64"), create=True), \
                     mock.patch.object(fetcher.shutil, "which", return_value="/usr/bin/dpkg-deb"), \
                     mock.patch.object(fetcher.subprocess, "run", side_effect=fake_extract):
                    fetcher.main()
                self.assertEqual(legacy.read_bytes(), b"legacy runtime sentinel")
                for name, data in payloads.items():
                    self.assertEqual((fetcher.RUNTIME_DIR / name).read_bytes(), data)
            finally:
                fetcher.RUNTIME_DIR, fetcher.FILES = previous_dir, previous_files
                fetcher.DEB_SHA256, os.sys.argv = previous_hash, previous_argv

    def test_bad_deb_hash_leaves_versioned_and_legacy_runtime_untouched(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            legacy = root / "app" / "wrapper.node"
            legacy.parent.mkdir()
            legacy.write_bytes(b"legacy runtime sentinel")
            deb = root / "runtime.deb"
            deb.write_bytes(b"wrong package")
            previous_dir, previous_hash, previous_argv = fetcher.RUNTIME_DIR, fetcher.DEB_SHA256, os.sys.argv
            fetcher.RUNTIME_DIR = root / "app" / fetcher.VERSION
            fetcher.DEB_SHA256 = "0" * 64
            try:
                os.sys.argv = [str(FETCHER), "--deb", str(deb)]
                with mock.patch.object(fetcher.os, "uname", return_value=mock.Mock(machine="x86_64"), create=True), \
                     mock.patch.object(fetcher.shutil, "which", return_value="/usr/bin/dpkg-deb"), \
                     self.assertRaises(SystemExit):
                    fetcher.main()
                self.assertEqual(legacy.read_bytes(), b"legacy runtime sentinel")
                self.assertFalse(fetcher.RUNTIME_DIR.exists())
            finally:
                fetcher.RUNTIME_DIR, fetcher.DEB_SHA256, os.sys.argv = previous_dir, previous_hash, previous_argv


if __name__ == "__main__":
    unittest.main()
