"""Download and extract the pinned official Windows QQ runtime for qsign."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

import qsign_log

LOGGER = qsign_log.get_logger("deepsuki.setup.windows", tag="setup")

VERSION = "9.9.38-55173"
URL = "https://qqdl.gtimg.cn/qqfile/QQNT/9.9.38/beta/8742bdc3/QQ9.9.38.55173_x64.exe"
INSTALLER_SHA256 = "210da461038eed54d757084d74cc9bee4a2f04ca4fbecab91d332b0b3b627e45"
REQUIRED = {
    "QQNT.dll": "8d082eebcae5744062f111c29a6ba1b9ef039f66cc6257a0ae405dfedbaec456",
    "ffmpeg.dll": "224e4707ec9e7298eef1882921f3eac34f6caf15810c76a77f527fea4d68322d",
    "resources/app/wrapper.node": "6f6e0dbde60ed2d1e11fe3bed9520e197b8ce074b8c8087d2fd3deb45f85e47a",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def valid_runtime(path: Path) -> bool:
    return all((path / name).is_file() and sha256(path / name) == digest for name, digest in REQUIRED.items())


def find_7zip() -> Path:
    bundle = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    candidates = [bundle / "7zip" / "7z.exe"]
    if shutil.which("7z"):
        candidates.append(Path(shutil.which("7z")))
    for var in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        if os.environ.get(var):
            candidates.append(Path(os.environ[var]) / "7-Zip" / "7z.exe")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise RuntimeError("找不到 7-Zip；请使用官方发布的完整应用程序包，或先安装 7-Zip。")


def prepare(runtime_dir: Path, installer: Path | None = None) -> Path:
    target = runtime_dir / VERSION
    if target.exists():
        if not valid_runtime(target):
            raise RuntimeError("现有 Windows QQ 运行时校验失败；未覆盖，请检查或移走运行时目录。")
        return target / "resources" / "app" / "wrapper.node"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qq-runtime-", dir=runtime_dir) as tmp:
        tmp = Path(tmp)
        setup = installer if installer is not None else tmp / "qq-setup.exe"
        if installer is None:
            LOGGER.info("正在下载腾讯官方 QQ 安装包，约 319 MiB…")
            with urllib.request.urlopen(URL, timeout=90) as response, setup.open("wb") as out:
                shutil.copyfileobj(response, out, length=1024 * 1024)
        if sha256(setup) != INSTALLER_SHA256:
            raise RuntimeError("官方 QQ 安装包 SHA-256 不匹配，已停止提取。")
        extracted = tmp / "extract"
        extracted.mkdir()
        LOGGER.info("正在提取官方运行时，不会安装或修改现有 QQ…")
        command = [str(find_7zip()), "x", "-y", f"-o{extracted}", str(setup), f"Files/versions/{VERSION}/*"]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        source = extracted / "Files" / "versions" / VERSION
        if not valid_runtime(source):
            raise RuntimeError("提取的 QQ 运行时文件校验失败。")
        os.rename(source, target)
    return target / "resources" / "app" / "wrapper.node"
