"""Optional smoke test: extract the Linux release and run its signing self-test."""
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.getenv("QSIGN_TEST_LINUX_DEB"), "set QSIGN_TEST_LINUX_DEB to the pinned 3.2.36-55173 DEB")
class LinuxPackageTests(unittest.TestCase):
    def test_packaged_service(self):
        with tempfile.TemporaryDirectory(prefix="qsign-release-") as temp:
            with tarfile.open(ROOT / "dist" / "DeepSuki-QSign-linux-x64.tar.gz") as archive:
                archive.extractall(temp, filter="data")
            env = dict(os.environ, DEEPSUKI_SIGNER_DEB=os.environ["QSIGN_TEST_LINUX_DEB"])
            result = subprocess.run(["bash", "start.sh", "--test"], cwd=Path(temp) / "DeepSuki-QSign",
                                    env=env, check=True, capture_output=True, text=True, timeout=180)
            self.assertIn("[selftest] PASS", result.stdout)


if __name__ == "__main__":
    unittest.main()
