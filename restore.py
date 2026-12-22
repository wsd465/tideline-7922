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
from contextlib import ExitStack
from apply_v2 import read_list
PROJECT_SHA = "efa809ad66db1a999d0e21d431d0e9347b1e3d8c04c48e08602584146890f3fb"
SUPPLEMENT_SHA = "6942e893ee66fbe80d887410950b6f84984b3931db863953583e5f2e30489982"
BASE_URL = ""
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


def volumes(version):
    new = version == 'v2.0'
    index = json.loads((HERE/('V2-parts.json' if new else 'parts.json')).read_text('utf8'))
    checks = read_list((HERE/('V2-Volumes.sha256' if new else 'Volumes.sha256')).read_text('utf8'))
    expected = (['V2-01-Project.zip','V2-02-Whitewater.zip','V2-03-Frames.zip'] if new
                else [f'BB-2730_{i:02d}_of_10.zip' for i in range(1,11)])
    if list(checks)!=expected or [v['name'] for v in index]!=expected:
        raise ValueError('Invalid ZIP inventory')
    for volume in index:
        name = volume['name']
        if checks[name]!=volume['sha256'] or sum(p['bytes'] for p in volume['parts'])!=volume['bytes']:
            raise ValueError(name)
        for j,part in enumerate(volume['parts'],1):
            if part['name']!=f'{name}.{j:03d}' or not 0<part['bytes']<=80*1024**2:
                raise ValueError(name)
    return index


def restore(folder, source, archives):
    target = folder/'BB-2730'
    if target.exists() or (source and (target.is_relative_to(source) or source.is_relative_to(target))):
        raise ValueError('Choose a new output directory, separate from v1.1.')
    with ExitStack() as stack:
        mapping = {}
        for path in archives:
            z = stack.enter_context(zipfile.ZipFile(path))
            for member in z.namelist():
                if not member.startswith('BB-2730/'):
                    raise ValueError(member)
                mapping[member[8:]] = z
        checkname = 'SHA256SUMS.txt'
        raw = mapping[checkname].read('BB-2730/'+checkname)
        if hashlib.sha256(raw).hexdigest()!=PROJECT_SHA:
            raise ValueError('Unexpected V2 content list')
        checks = read_list(raw.decode('utf8'))
        checks[checkname]=PROJECT_SHA
        for key in checks:
            if key not in mapping and (not source or not (source/key).is_file()):
                raise FileNotFoundError('Missing v1.1 file: '+key)
        target.mkdir(parents=True,exist_ok=False)
        for j,(key,expected) in enumerate(checks.items(),1):
            dest = target/key
            dest.parent.mkdir(parents=True, exist_ok=True)
            if key in mapping:
                reader = mapping[key].open('BB-2730/'+key)
            else:
                original = (source/key).resolve(strict=True)
                if not original.is_relative_to(source):
                    raise ValueError(key)
                reader = original.open('rb')
            with reader, dest.open('xb') as output:
                shutil.copyfileobj(reader,output,1024*1024)
            if digest(dest)!=expected:
                raise ValueError('Checksum mismatch: '+key)
            if not j%500:
                print('VERIFIED',j,flush=True)
        print('V2.1 RESTORED AND VERIFIED',len(checks),target,flush=True)
    subprocess.run([sys.executable,str(HERE/'verify_tide.py'),str(target),'--quick'],check=True)


def main():
    global BASE_URL
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--base',type=Path,help='Existing complete v1.1 BB-2730 directory')
    parser.add_argument('--parts-dir',type=Path,help='Read local release parts in place of HTTPS')
    parser.add_argument('--v2',action='store_true',help='Source specified with --base is an already restored v2.0 project')
    parser.add_argument('--zip-only',action='store_true',help='Assemble the three V2 ZIPs and the v2.1 supplement')
    args = parser.parse_args()
    folder=args.output.resolve()
    source=args.base.resolve(strict=True) if args.base else None
    if source and (not (source/'01_project/main.blend').is_file() or folder.is_relative_to(source)):
        raise ValueError('Supply the original BB-2730 folder and a separate destination')
    if not args.zip_only and (folder/'BB-2730').exists():
        raise FileExistsError('Use a new output directory to preserve existing projects')
    folder.mkdir(parents=True,exist_ok=True)
    if args.v2 and not source:
        parser.error('--v2 requires --base pointing to a complete v2.0 project')
    supplement = HERE/'V2.1-04-Rights.zip'
    if digest(supplement)!=SUPPLEMENT_SHA:
        raise ValueError('Invalid v2.1 supplement')
    archives=[]
    for version in ([] if args.v2 else ['v2.0'] if source or args.zip_only else ['v1.1','v2.0']):
        BASE_URL = 'https://github.com/wsd465/tideline-7922/releases/download/'+version+'/'
        for volume in volumes(version):
            archives.append(assemble(volume,folder,args.parts_dir))
            print('ZIP SHA256 OK',volume['name'],flush=True)
    archives.append(supplement)
    print('ZIP SHA256 OK',supplement.name,flush=True)
    if args.zip_only:
        out=folder/supplement.name
        if not out.exists():shutil.copyfile(supplement,out)
        if digest(out)!=SUPPLEMENT_SHA:raise ValueError('Conflicting rights ZIP in output')
    else:
        restore(folder,source,archives)


if __name__=='__main__':
    main()
