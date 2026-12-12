"""Build an offline Windows installer using NSIS and digest-pinned inputs."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "build" / "windows"
OUT = ROOT / "dist"
APP = ("sol.py", "tickets.py", "diagnostics.py", "index.html", "diagnostics.html", "helpdesk.html")
RUNTIME = "https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip"
WHEEL = ("https://files.pythonhosted.org/packages/b4/90/"
         "e2159492b5426be0c1fef7acba807a03511f97c5f86b3caeda6ad92351a7/"
         "psutil-7.2.2-cp37-abi3-win_amd64.whl")
INPUTS = {
    RUNTIME: "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964",
    WHEEL: "eb7e81434c8d223ec4a219b5fc1c47d0417b12be7ea866e24fb5ad6e84b3d988",
}
NAME = "SOL-1.0.0-rc1-win-x64.exe"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(url, expected):
    target = WORK / url.rsplit("/", 1)[1]
    if not target.exists() or digest(target) != expected:
        with urlopen(url, timeout=90) as response:
            target.write_bytes(response.read())
    if digest(target) != expected:
        raise ValueError(f"Dependency digest mismatch: {target.name}")
    return target


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(exist_ok=True)
    stage = WORK / "payload"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir()
    if (ROOT / "requirements.txt").read_text().strip() != "psutil==7.2.2":
        raise ValueError("Review the pinned wheel before changing runtime requirements")
    for url, sha in INPUTS.items():
        with ZipFile(fetch(url, sha)) as package:
            package.extractall(stage)
    for name in APP:
        shutil.copyfile(ROOT / name, stage / name)
    paths = sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
    hashes = {p: digest(stage / p) for p in paths}
    manifest = json.dumps(hashes, sort_keys=True, indent=2) + "\n"
    (stage / "manifest.json").write_bytes(manifest.encode())
    (OUT / "manifest.json").write_bytes(manifest.encode())
    paths.append("manifest.json")
    dirs = sorted({str(p.parent.relative_to(stage)) for p in stage.rglob("*") if p.is_file()})
    lines = ['Delete "$INSTDIR\\' + name.replace("/", "\\") + '"' for name in paths]
    lines.extend('RMDir "$INSTDIR\\' + d + '"' for d in reversed(dirs) if d != ".")
    (WORK / "remove.nsh").write_text("\n".join(lines), encoding="utf-8")
    compiler = sys.argv[1] if len(sys.argv) > 1 else "makensis"
    subprocess.run([compiler, str(ROOT / "packaging" / "setup.nsi")], check=True, cwd=ROOT)
    installer = OUT / NAME
    (OUT / "SHA256SUMS.txt").write_bytes(f"{digest(installer)}  {NAME}\n".encode())
    print(f"Built {installer.name} with {len(paths)} payload files")


if __name__ == "__main__":
    main()
