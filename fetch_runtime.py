#!/usr/bin/env python3
"""Fetch the pinned Linux QQ runtime and extract required libraries."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request

import qsign_log

LOGGER = qsign_log.get_logger("deepsuki.setup.linux", tag="setup", split_stderr=False)

VERSION = "3.2.36-55173"
# The checksum below is from the unofficial QQ-Releases mirror, not Tencent.
URL = "https://qqdl.gtimg.cn/qqfile/QQNTV2/9.9.38/release/94678ac2/QQ_3.2.36_261202_amd64_01.deb"
MIRROR_URL = "https://github.com/a1515333102/QQ-Releases/releases/download/9.9.38%2B3.2.36/QQ_3.2.36_261202_amd64_01.deb"
DEB_SHA256 = "a294bfa86aa1c660734a061301ee3fe39b3349d707cd27f7bbaf0cb3d6621ec9"
FILES = {
    "wrapper.node": "81e4fc55328996902706dedecddb145114a74bf805702632ac6685027bd23c77",
    "sharp-lib/libvips-cpp.so.42": "cbe67a60b2a772c4c1675c9c28d7f8400e65c68a214f1f178d378ec5cad67205",
}
ROOT = Path(__file__).resolve().parent
RUNTIME_DIR = ROOT / "app" / VERSION


def digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def download_runtime_deb(target: Path, mirror_first: bool = False) -> None:
    sources = [(MIRROR_URL, "QQ-Releases unofficial mirror")] if mirror_first else [
        (URL, "Tencent CDN"),
        (MIRROR_URL, "QQ-Releases unofficial mirror"),
    ]
    for index, (url, label) in enumerate(sources):
        if label.startswith("QQ-Releases"):
            LOGGER.warning(f"Downloading {VERSION} from {label}; its SHA-256 is mirror-provided, not Tencent-issued")
        else:
            LOGGER.info(f"Downloading Tencent QQ runtime {VERSION}")
        try:
            with urllib.request.urlopen(url, timeout=60) as response, target.open("wb") as out:
                shutil.copyfileobj(response, out, length=1024 * 1024)
            return
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if index + 1 < len(sources):
                LOGGER.warning(f"Tencent CDN download failed ({exc}); falling back to QQ-Releases unofficial mirror")
                continue
            if mirror_first:
                raise SystemExit(f"QQ-Releases mirror download failed ({exc})") from exc
            raise SystemExit(f"Tencent CDN and QQ-Releases mirror downloads failed ({exc})") from exc


def main() -> None:
    qsign_log.init_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deb", type=Path, help="use an existing copy of the pinned DEB")
    parser.add_argument("--mirror", action="store_true", help="explicitly use the unofficial QQ-Releases mirror if Tencent CDN is unavailable")
    args = parser.parse_args()
    if os.uname().machine != "x86_64":
        raise SystemExit(f"Runtime package {VERSION} requires x86_64")
    if not shutil.which("dpkg-deb"):
        raise SystemExit("dpkg-deb is required to extract the runtime package")
    if all((RUNTIME_DIR / name).is_file() and digest(RUNTIME_DIR / name) == expected for name, expected in FILES.items()):
        LOGGER.success(f"Runtime {VERSION} libraries already verified")
        return
    with tempfile.TemporaryDirectory(prefix="deepsuki-runtime-") as temp:
        temp = Path(temp)
        deb = args.deb
        if deb is None:
            deb = temp / "runtime.deb"
            use_mirror = args.mirror or os.environ.get("DEEPSUKI_QQ_RUNTIME_MIRROR") == "1"
            download_runtime_deb(deb, mirror_first=use_mirror)
        if digest(deb) != DEB_SHA256:
            raise SystemExit("Runtime DEB SHA-256 mismatch; no files installed")
        extracted = temp / "extract"
        subprocess.run(["dpkg-deb", "--extract", str(deb), str(extracted)], check=True)
        source = extracted / "opt/QQ/resources/app"
        for name, expected in FILES.items():
            path = source / name
            if not path.is_file() or digest(path) != expected:
                raise SystemExit(f"Extracted file failed SHA-256 validation: {name}")
        RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
        for name in FILES:
            target = RUNTIME_DIR / name
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + ".tmp")
            shutil.copyfile(source / name, temporary)
            os.replace(temporary, target)
        LOGGER.success(f"Verified runtime {VERSION} libraries installed locally")


if __name__ == "__main__":
    main()
