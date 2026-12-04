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

VERSION = "9.9.37-54395"
URL = "https://qqdl.gtimg.cn/qqfile/QQNT/9.9.37/beta/a2ca1b61/QQ9.9.37.54395_x64.exe"
INSTALLER_SHA256 = "5cd7c13e36b391f88b2ad272fa870d74f476135b64244844ec0ad7ac7b411b48"
REQUIRED = {
    "QQNT.dll": "cead5c2d4e1e1ffc953abd85dd8bd875087bf6b9c9c09f22909dbde376c467d7",
    "ffmpeg.dll": "5cac5d50179c5c848605bdcbbda307dbe28bf666428dec5f11c8423ba09e9b73",
    "resources/app/wrapper.node": "fed532ad58d2404dcedf2858554e8fa52a5f4e65b271c008d2faca4011d7d4a2",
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
            print("正在下载腾讯官方 QQ 安装包，约 319 MiB…", flush=True)
            with urllib.request.urlopen(URL, timeout=90) as response, setup.open("wb") as out:
                shutil.copyfileobj(response, out, length=1024 * 1024)
        if sha256(setup) != INSTALLER_SHA256:
            raise RuntimeError("官方 QQ 安装包 SHA-256 不匹配，已停止提取。")
        extracted = tmp / "extract"
        extracted.mkdir()
        print("正在提取官方运行时，不会安装或修改现有 QQ…", flush=True)
        command = [str(find_7zip()), "x", "-y", f"-o{extracted}", str(setup), f"Files/versions/{VERSION}/*"]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        source = extracted / "Files" / "versions" / VERSION
        if not valid_runtime(source):
            raise RuntimeError("提取的 QQ 运行时文件校验失败。")
        os.rename(source, target)
    return target / "resources" / "app" / "wrapper.node"
