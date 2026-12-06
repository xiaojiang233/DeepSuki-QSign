"""One-command Windows launcher for the self-hosted signing service."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

import prepare_windows
import qsign_log

LOGGER = qsign_log.get_logger("deepsuki.launcher", tag="launcher")


def main() -> int:
    qsign_log.init_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", type=Path, help="use a previously downloaded official QQ installer")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18080)
    parser.add_argument("--test", action="store_true", help="prepare and test the worker, then exit")
    args = parser.parse_args()
    if os.name != "nt" or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise RuntimeError("此启动程序需要 Windows x64。")
    if not 1 <= args.port <= 65535:
        raise RuntimeError("端口必须在 1–65535 之间。")
    base = Path(os.environ.get("DEEPSUKI_QSIGN_HOME") or Path(os.environ["LOCALAPPDATA"]) / "DeepSuki-QSign")
    base.mkdir(parents=True, exist_ok=True)
    worker_base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    worker = worker_base / "bin" / "qsign_worker.exe"
    if not worker.is_file():
        raise RuntimeError("缺少 qsign_worker.exe，请使用完整发布包或先从源码构建。")
    wrapper = prepare_windows.prepare(base / "runtime", args.installer)
    os.environ["DEEPSUKI_WRAPPER_PATH"] = str(wrapper)
    os.environ["DEEPSUKI_QSIGN_WORKER"] = str(worker)
    os.environ.setdefault("DEEPSUKI_QSIGN_DATA_DIR", str(base / "data"))
    with tempfile.TemporaryDirectory(prefix="qsign-probe-", dir=base) as probe_dir:
        environment = dict(os.environ, APPDATA=probe_dir, LOCALAPPDATA=probe_dir, USERPROFILE=probe_dir)
        check = subprocess.run([str(worker), "--check"], capture_output=True, text=True,
                               cwd=probe_dir, env=environment, timeout=30)
    if check.returncode or not json.loads(check.stdout).get("ok"):
        raise RuntimeError("Windows QQ 运行时加载失败，请检查依赖和版本。")
    if args.test:
        with tempfile.TemporaryDirectory(prefix="qsign-selftest-", dir=base) as test_dir:
            environment = dict(os.environ, APPDATA=test_dir, LOCALAPPDATA=test_dir, USERPROFILE=test_dir)
            init = f"INIT 0 {'0' * 32} - hex:{test_dir.encode('utf-8').hex()} 25"
            commands = init + "\nSIGN wtlogin.trans_emp 4096 0011223344556677\nQUIT\n"
            proc = subprocess.run([str(worker)], input=commands, capture_output=True, text=True,
                                  env=environment, cwd=test_dir, timeout=60)
            rows = [json.loads(line) for line in proc.stdout.splitlines()]
            if proc.returncode or len(rows) != 3 or not all(row.get("ok") for row in rows) or not rows[1].get("sign"):
                raise RuntimeError("签名服务自测失败。")
        LOGGER.success("Windows 原生运行时和签名自测通过。")
        return 0
    os.environ["DEEPSUKI_QSIGN_HOST"] = args.host
    os.environ["DEEPSUKI_QSIGN_PORT"] = str(args.port)
    LOGGER.info(f"签名服务地址：http://{args.host}:{args.port}/sign")
    LOGGER.info("将此地址写入 QQNT 的 qq.sign_url，按 Ctrl+C 停止。")
    import qsign_server
    sys.argv = [sys.argv[0]]
    return qsign_server.main()


if __name__ == "__main__":
    qsign_log.init_console()
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        LOGGER.error(f"启动失败：{error}")
        if getattr(sys, "frozen", False) and sys.stdin.isatty():
            input("按 Enter 退出…")
        raise SystemExit(1)
