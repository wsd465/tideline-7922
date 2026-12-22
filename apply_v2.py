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
    from restore import restore, SUPPLEMENT_SHA
    archives=[]
    for name,digest in checks.items():
        if sha(HERE/name)!=digest:raise ValueError(name)
        archives.append(HERE/name)
    supplement=HERE/'V2.1-04-Rights.zip'
    if sha(supplement)!=SUPPLEMENT_SHA:raise ValueError(supplement)
    restore(output.parent,source,archives+[supplement])

if __name__=='__main__':main()
