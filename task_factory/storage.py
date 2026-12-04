import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import struct
import tempfile
import zlib


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False,
                                     encoding="utf-8", newline="\n") as staged:
        try:
            json.dump(data, staged, indent=2, sort_keys=True, ensure_ascii=False)
            staged.write("\n")
        except BaseException:
            staged.close()
            Path(staged.name).unlink(missing_ok=True)
            raise
    try:
        os.replace(staged.name, path)
    finally:
        Path(staged.name).unlink(missing_ok=True)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def git(repo, *args, data=None):
    result = subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True,
                            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip() or str(args))
    return result.stdout


def sha_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_digest(folder):
    digest = hashlib.sha256()
    entries = (p for p in folder.rglob("*") if p.is_file())
    for path in sorted(entries, key=lambda p: p.relative_to(folder).as_posix()):
        rel = path.relative_to(folder).as_posix()
        digest.update(rel.encode() + b"\0" + bytes.fromhex(sha_file(path)))
    return digest.hexdigest()


def pack_revision(repo, revision):
    """A shallow Git pack preserves the real commit without network access at runtime."""
    objects = git(repo, "ls-tree", "-r", "-t", revision).splitlines()
    hashes = {entry.split(b"\t", 1)[0].split()[2] for entry in objects}
    hashes.update({revision.encode(), git(repo, "rev-parse", revision + "^{tree}").strip()})
    # pack-objects can reuse the original repository's storage order even with
    # delta reuse disabled. Encode an ordinary version-2 pack in object-ID order.
    ordered = sorted(hashes)
    batch = io.BytesIO(git(repo, "cat-file", "--batch", data=b"\n".join(ordered) + b"\n"))
    pack = bytearray(b"PACK" + struct.pack(">II", 2, len(ordered)))
    types = {b"commit": 1, b"tree": 2, b"blob": 3}
    for expected in ordered:
        oid, kind, size_text = batch.readline().split()
        size = int(size_text)
        body = batch.read(size)
        if oid != expected or len(body) != size or batch.read(1) != b"\n":
            raise ValueError("Incomplete Git object stream")
        header = (types[kind] << 4) | (size & 15)
        size >>= 4
        while size:
            pack.append(header | 128)
            header, size = size & 127, size >> 7
        pack.append(header)
        # Stored DEFLATE blocks avoid compressor-version differences between hosts.
        pack.extend(b"\x78\x01")
        for offset in range(0, max(1, len(body)), 65535):
            chunk = body[offset:offset + 65535]
            pack.extend(struct.pack("<BHH", int(offset + len(chunk) == len(body)), len(chunk), len(chunk) ^ 65535))
            pack.extend(chunk)
        pack.extend(struct.pack(">I", zlib.adler32(body)))
    pack.extend(hashlib.sha1(pack).digest())
    return bytes(pack)


def restore(folder, pack, revision):
    folder.mkdir(parents=True)
    git(folder, "init", "-q")
    git(folder, "config", "core.autocrlf", "false")
    git(folder, "index-pack", "--stdin", data=pack.read_bytes())
    put(folder / ".git/shallow", revision + "\n")
    git(folder, "checkout", "-q", "--detach", revision)
