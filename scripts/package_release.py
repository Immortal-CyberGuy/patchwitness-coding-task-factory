"""Create the judge handoff from the public project and its verified evidence."""
import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    verdict = json.loads((root / "evidence/decision/decision.json").read_text(encoding="utf-8"))
    if verdict["status"] != "passed":
        raise ValueError("The release decision has open gates")
    target = args.out.resolve()
    if target.exists():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    files = [root / name for name in ("README.md", "PRD.md", "pytest.ini", "requirements-native.txt",
                                      ".gitignore", ".gitattributes")]
    for name in ("task_factory", "scripts", "tests", "release", "history", "examples", "evidence"):
        for p in (root / name).rglob("*"):
            if p.is_file() and not p.is_symlink() and not any(part in {".git", "__pycache__", ".pytest_cache"} for part in p.parts):
                files.append(p)
    key = os.environ.get("GEMINI_API_KEY", "").encode()
    staged = tempfile.NamedTemporaryFile(dir=target.parent, suffix=".partial", delete=False)
    staged.close()
    stage = Path(staged.name)
    try:
        with zipfile.ZipFile(stage, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for p in sorted(files, key=lambda item: item.relative_to(root).as_posix()):
                rel = p.relative_to(root).as_posix()
                data = p.read_bytes()
                if key and key in data:
                    raise ValueError("Configured API key found in " + rel)
                info = zipfile.ZipInfo(rel, date_time=(2026, 12, 4, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | (0o755 if p.suffix == ".sh" else 0o644)) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, data)
        with zipfile.ZipFile(stage) as archive:
            bad = archive.testzip()
            if bad or len(archive.namelist()) != len(files):
                raise ValueError("Archive verification failed: " + str(bad))
        if target.exists():
            raise FileExistsError(target)
        # Keep the original archive intact if a concurrent packager finished first.
        try:
            os.link(stage, target)
        except OSError as exc:
            if exc.errno not in {errno.EPERM, errno.EACCES, errno.ENOTSUP, errno.EXDEV}:
                raise
            with target.open("xb") as dest:
                try:
                    with stage.open("rb") as src:
                        shutil.copyfileobj(src, dest)
                except BaseException:
                    dest.close()
                    target.unlink(missing_ok=True)
                    raise
    finally:
        stage.unlink(missing_ok=True)
    print(f"{len(files)} files, {target.stat().st_size} bytes, SHA-256 {hashlib.sha256(target.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
