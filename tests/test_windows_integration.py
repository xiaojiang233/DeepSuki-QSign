"""Opt-in integration test against the user's pinned Windows runtime."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "nt" and os.getenv("QSIGN_TEST_WRAPPER") and os.getenv("QSIGN_TEST_WORKER"),
                     "set QSIGN_TEST_WRAPPER and QSIGN_TEST_WORKER on Windows")
class WindowsRuntimeTests(unittest.TestCase):
    def test_worker_rejects_unrecognized_runtime(self):
        with tempfile.TemporaryDirectory(prefix="qsign-invalid-") as data:
            invalid = Path(data) / "wrapper.node"
            invalid.write_bytes(b"not the pinned runtime")
            env = dict(os.environ, DEEPSUKI_WRAPPER_PATH=str(invalid))
            proc = subprocess.run([os.environ["QSIGN_TEST_WORKER"], "--check"], env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(json.loads(proc.stdout)["error"], "unsupported wrapper SHA-256")

    def test_sign_and_security_channel(self):
        with tempfile.TemporaryDirectory(prefix="qsign test ") as data:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            env = dict(os.environ, DEEPSUKI_WRAPPER_PATH=os.environ["QSIGN_TEST_WRAPPER"],
                       DEEPSUKI_QSIGN_WORKER=os.environ["QSIGN_TEST_WORKER"], DEEPSUKI_QSIGN_DATA_DIR=data,
                       DEEPSUKI_QSIGN_HOST="127.0.0.1", DEEPSUKI_QSIGN_PORT=str(port),
                       DEEPSUKI_QSIGN_API_TOKEN="fixture-test-token")
            proc = subprocess.Popen([sys.executable, str(ROOT / "qsign_server.py")], env=env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            url = f"http://127.0.0.1:{port}"
            def post(path, value):
                request = urllib.request.Request(url + path, data=json.dumps(value).encode(),
                    headers={"Content-Type": "application/json", "Authorization": "Bearer fixture-test-token"})
                with urllib.request.urlopen(request, timeout=15) as response:
                    return json.load(response)
            try:
                for _ in range(100):
                    try:
                        with urllib.request.urlopen(url + "/healthz", timeout=1) as r:
                            self.assertEqual(json.load(r)["engine"], "qsec-wrapper-node-windows")
                            break
                    except OSError:
                        if proc.poll() is not None:
                            self.fail("sign server exited")
                        time.sleep(.1)
                else:
                    self.fail("sign server did not start")
                result = post("/sign", {"cmd": "wtlogin.trans_emp", "seq": 4096,
                                        "src": "0011223344556677", "uin": "1234567"})
                self.assertTrue(result["value"]["sign"])
                reqs = result.get("channel_requests", [])
                for _ in range(20):
                    if reqs:
                        break
                    reqs = post("/channel/poll", {"wait_ms": 200})["requests"]
                self.assertTrue(reqs)
                request = reqs[0]
                self.assertTrue(post("/channel/complete", {"id": request["id"], "ok": True,
                                "cmd": request["cmd"], "data": "08001000"})["ok"])
                self.assertTrue(post("/channel/close", {})["ok"])
            finally:
                proc.terminate()
                proc.wait(timeout=10)


if __name__ == "__main__":
    unittest.main()
