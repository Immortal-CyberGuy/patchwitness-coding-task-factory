"""Package the public project, presentation and verified evaluation evidence."""
import argparse
import errno
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile


VIDEO_PATH = "submission/PatchWitness-demo.mp4"
SUBMISSION_FILES = ("submission/PatchWitness.pdf", "submission/PatchWitness.pptx",
                    "licenses/Click-BSD-3-Clause.txt")


def release_files(root):
    names = set(SUBMISSION_FILES)
    if (root / ".git").exists():
        listing = subprocess.check_output(["git", "-C", str(root), "ls-files", "--cached", "-z"])
        names.update(os.fsdecode(name) for name in listing.split(b"\0") if name)
    else:
        # GitHub source archives have no index. Read the public source and evidence
        # directories explicitly so local runs, build products and environment files stay out.
        names.update(("README.md", "pytest.ini", "requirements-native.txt",
                      ".gitignore", ".gitattributes"))
        for folder in ("task_factory", "scripts", "tests", "release", "evidence", "licenses"):
            for directory, children, files in os.walk(root / folder):
                children[:] = [part for part in children if not part.startswith(".") and
                               part not in {"__pycache__", "runs", "work", "dist"} and
                               not part.endswith((".egg-info", ".partial"))]
                for filename in files:
                    if filename.startswith(".") and filename != ".gitattributes":
                        continue
                    path = Path(directory) / filename
                    if not filename.endswith((".pyc", ".pyo", ".partial")) and not path.is_symlink():
                        names.add(path.relative_to(root).as_posix())
    names.discard(VIDEO_PATH)
    return {name: root / name for name in names}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--video", type=Path, help="Include the published demo MP4 in the offline handoff")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    target = args.out.resolve()
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(prefix="patchwitness-release-") as audit:
        subprocess.run([sys.executable, "-m", "task_factory", "release-report",
                        "--run", "release", "--evidence", "evidence", "--out", str(Path(audit) / "decision")],
                       cwd=root, check=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    files = release_files(root)
    if args.video:
        with args.video.open("rb") as stream:
            if stream.read(12)[4:8] != b"ftyp":
                parser.error("--video must be an MP4 file")
        files[VIDEO_PATH] = args.video
    key = os.environ.get("GEMINI_API_KEY", "").encode()
    staged = tempfile.NamedTemporaryFile(dir=target.parent, suffix=".partial", delete=False)
    staged.close()
    stage = Path(staged.name)
    try:
        with zipfile.ZipFile(stage, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for rel, p in sorted(files.items()):
                if p.is_symlink() or not p.is_file():
                    raise ValueError("Missing or unsupported release file: " + rel)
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
