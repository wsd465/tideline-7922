"""Apply #7922 V2 in a new directory. Python 3.11 or later. Original files stay untouched."""
import hashlib, shutil, sys, zipfile, subprocess
from pathlib import Path, PurePosixPath
from contextlib import ExitStack

HERE = Path(__file__).resolve().parent
def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()
def read_list(text):
    result={}
    for line in text.splitlines():
        digest,name=line.split('  ',1)
        p=PurePosixPath(name)
        if (len(digest)!=64 or name in result or p.is_absolute() or '..' in p.parts
                or ':' in name or '\\' in name or p.as_posix()!=name):
            raise ValueError(name)
        result[name]=digest
    return result
def main():
    if len(sys.argv)!=3:sys.exit('python apply_v2.py path/to/v1/BB-2730 new_parent')
    source=Path(sys.argv[1]).resolve(strict=True)
    output=Path(sys.argv[2]).resolve()/'BB-2730'
    if (output.exists() or output.is_relative_to(source) or source.is_relative_to(output)
            or not (source/'01_project/main.blend').is_file()):
        raise ValueError('Provide the complete v1.1 project and a new output location.')
    checks=read_list((HERE/'V2-Volumes.sha256').read_text('utf8'))
    if list(checks)!=['V2-01-Project.zip','V2-02-Whitewater.zip','V2-03-Frames.zip']:
        raise ValueError('Check the V2 package index.')
    files={}
    with ExitStack() as stack:
        for name,digest in checks.items():
            if sha(HERE/name)!=digest:raise ValueError(name)
            print('ZIP SHA256 OK',name,flush=True)
            z=stack.enter_context(zipfile.ZipFile(HERE/name))
            for member in z.namelist():
                if not member.startswith('BB-2730/') or member[8:] in files:raise ValueError(member)
                files[member[8:]]=z
        name='SHA256SUMS.txt'
        raw=files[name].read('BB-2730/'+name)
        index=read_list(raw.decode('utf8'))
        index[name]=hashlib.sha256(raw).hexdigest()
        if not set(files)<=set(index):raise ValueError('Unlisted patch files')
        for k in index:
            if k not in files and not (source/k).is_file():raise FileNotFoundError(source/k)
        output.mkdir(parents=True,exist_ok=False)
        for i,(rel,h) in enumerate(index.items(),1):
            dest=output/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            if rel in files:
                inp=files[rel].open('BB-2730/'+rel)
            else:
                original=(source/rel).resolve(strict=True)
                if not original.is_relative_to(source):raise ValueError(rel)
                inp=original.open('rb')
            with inp, dest.open('xb') as out:
                shutil.copyfileobj(inp,out,1024*1024)
            if sha(dest)!=h:raise ValueError('Mismatched file: '+rel)
            if i%500==0:print('VERIFIED',i,flush=True)
        print('RESTORED',len(index),'files,',len(files),'from V2',flush=True)
    print('RUNUP AND PARTICLES',flush=True)
    subprocess.run([sys.executable,str(HERE/'verify_tide.py'),str(output),'--quick'],check=True)
    print('V2 RESTORE PASS',flush=True)
if __name__=='__main__':main()

