"""Restore BB-2730 from public release files or a local set of parts (Python 3.11+)."""
import argparse
import hashlib
import http.client
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile


HERE = Path(__file__).resolve().parent
BASE_URL = "https://github.com/wsd465/tideline-7922/releases/download/v1.1/"
# The release ZIPs predate the project owner's confirmation on 2026-12-16.
UPDATED_DOCUMENTS = {
    "BB-2730/02_assets/权属与授权附件.md",
    "BB-2730/交付说明.md",
    "BB-2730/manifest.json",
    "BB-2730/SHA256SUMS.txt",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_part(name, size, local):
    if local:
        with (local / name).open("rb") as source:
            return source.read(size + 1)
    # Windows curl uses the system certificate store.
    if sys.platform == "win32" and shutil.which("curl.exe"):
        return subprocess.check_output([
            "curl.exe", "-q", "--fail", "--silent", "--show-error", "--location",
            "--proto", "=https", "--connect-timeout", "30", "--max-time", "3600",
            "--max-filesize", str(size), BASE_URL + name,
        ])
    with urllib.request.urlopen(BASE_URL + name, timeout=120) as source:
        return source.read(size + 1)


def fetch(part, local):
    name = part["name"]
    for attempt in range(4):
        try:
            data = read_part(name, part["bytes"], local)
            if len(data) != part["bytes"] or hashlib.sha256(data).hexdigest() != part["sha256"]:
                raise ValueError(f"Part checksum mismatch: {name}")
            return data
        except (OSError, http.client.HTTPException, subprocess.CalledProcessError, ValueError) as error:
            if local or attempt == 3:
                raise
            print(f"{name}: {error}. Retrying...", flush=True)
            time.sleep(5 * (attempt + 1))


def assemble(volume, folder, local):
    archive = folder / volume["name"]
    if archive.exists():
        if digest(archive) != volume["sha256"]:
            raise ValueError(f"Existing ZIP has a different checksum: {archive}")
        return archive
    partial = archive.with_suffix(".zip.partial")
    partial.touch(exist_ok=True)
    with partial.open("r+b") as output:
        for part in volume["parts"]:
            start = output.tell()
            block = output.read(part["bytes"])
            if len(block) == part["bytes"] and hashlib.sha256(block).hexdigest() == part["sha256"]:
                continue
            output.seek(start)
            output.truncate()
            output.write(fetch(part, local))
            output.flush()
            print("SHA256 OK", part["name"], flush=True)
        output.truncate()
    if digest(partial) != volume["sha256"]:
        raise ValueError(f"ZIP checksum mismatch: {partial}")
    partial.replace(archive)
    return archive


def extract(archive, folder):
    with zipfile.ZipFile(archive) as source:
        for entry in source.infolist():
            path = PurePosixPath(entry.filename)
            if (not path.parts or path.parts[0] != "BB-2730" or ".." in path.parts
                    or "\\" in entry.filename or ":" in entry.filename or entry.is_dir()):
                raise ValueError(f"Unexpected archive path: {entry.filename}")
            target = folder.joinpath(*path.parts)
            if not target.resolve().is_relative_to(folder):
                raise ValueError(f"Unsafe path: {entry.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
                temp = Path(scratch) / "file"
                if entry.filename in UPDATED_DOCUMENTS:
                    shutil.copyfile(HERE / entry.filename, temp)
                    if target.exists():
                        current = digest(target)
                        if current == digest(temp):
                            continue
                        with source.open(entry) as original:
                            if current != hashlib.file_digest(original, "sha256").hexdigest():
                                raise FileExistsError(f"Locally edited document: {target}")
                    temp.replace(target)
                    print("DOCUMENT", entry.filename, flush=True)
                    continue
                with source.open(entry) as reader, temp.open("xb") as writer:
                    shutil.copyfileobj(reader, writer, 1024 * 1024)
                if target.exists():
                    if digest(temp) != digest(target):
                        raise FileExistsError(f"Use a fresh output directory: {target}")
                else:
                    temp.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Separate directory for ZIP files and restored project")
    parser.add_argument("--parts-dir", type=Path, help="Use already downloaded release parts")
    args = parser.parse_args()
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    volumes = json.loads((HERE / "parts.json").read_text("utf8"))
    checks = dict(line.split("  ", 1)[::-1] for line in
                  (HERE / "Volumes.sha256").read_text("utf8").splitlines())
    if len(volumes) != 10 or len(checks) != 10:
        raise ValueError("Expected ten ZIP files")
    for number, volume in enumerate(volumes, 1):
        name = f"BB-2730_{number:02d}_of_10.zip"
        if volume["name"] != name or volume["sha256"] != checks[name]:
            raise ValueError(f"Invalid volume index: {name}")
        for i, part in enumerate(volume["parts"], 1):
            if part["name"] != f"{name}.{i:03d}" or not 0 < part["bytes"] <= 80 * 1024**2:
                raise ValueError(f"Invalid part index: {name}")
        archive = assemble(volume, folder, args.parts_dir)
        print("ZIP SHA256 OK", name, flush=True)
        extract(archive, folder)
    project = folder / "BB-2730"
    if digest(project / "SHA256SUMS.txt") != digest(HERE / "BB-2730" / "SHA256SUMS.txt"):
        raise ValueError("Unexpected project checksum manifest")
    subprocess.run([sys.executable, str(HERE / "verify_tide.py"), str(project)], check=True)
    print("RESTORED AND VERIFIED", project)


if __name__ == "__main__":
    main()
