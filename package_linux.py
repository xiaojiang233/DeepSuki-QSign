"""Package the Linux x86-64 worker, launcher and stub libraries without QQ binaries."""
from pathlib import Path
import tarfile

root = Path(__file__).resolve().parent
files = [root / name for name in ("README.md", "LICENSE", "qsign_server.py", "qsign_log.py", "start.sh", "stop.sh", "fetch_runtime.py")]
files += [root / "bin" / "qsign_worker"]
for name in ("src", "systemd", "stub", "stub_headless"):
    directory = root / name
    if not directory.is_dir():
        raise SystemExit(f"Missing {name}; run bash src/build.sh first")
    files.extend(path for path in directory.iterdir() if path.is_file())
if any(not path.is_file() or path.is_symlink() for path in files):
    raise SystemExit("Release inputs must be regular files; run bash src/build.sh first")
output = root / "dist" / "DeepSuki-QSign-linux-x64.tar.gz"
output.parent.mkdir(exist_ok=True)
with tarfile.open(output, "w:gz") as package:
    for path in sorted(files):
        package.add(path, "DeepSuki-QSign/" + path.relative_to(root).as_posix(), recursive=False)
print(output)
