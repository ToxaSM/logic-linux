"""Build portable source bundles using only Python's standard library."""
from pathlib import Path
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
NAME = "logic-linux-1.0.1"


def main():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    files = [ROOT / name for name in ("README.md", "NOTICE.md", "LICENSE", "run.sh", "run.py")]
    for folder in ("logic_linux", "examples", "tests", "tools", "packaging"):
        files += [p for p in (ROOT / folder).rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"]

    def permissions(info):
        info.mode = 0o755 if info.name.endswith("run.sh") else 0o644
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        return info

    with tarfile.open(dist / f"{NAME}.tar.gz", "w:gz") as archive:
        for path in sorted(files):
            archive.add(path, arcname=f"{NAME}/{path.relative_to(ROOT).as_posix()}", filter=permissions)
    with zipfile.ZipFile(dist / f"{NAME}.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            name = f"{NAME}/{path.relative_to(ROOT).as_posix()}"
            info = zipfile.ZipInfo.from_file(path, name)
            info.create_system = 3
            info.external_attr = (0o100755 if path.name == "run.sh" else 0o100644) << 16
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    for path in sorted(dist.glob(f"{NAME}.*")):
        print(f"{path.name}: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
