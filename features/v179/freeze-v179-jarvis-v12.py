#!/usr/bin/env python3
"""Freeze the actual user-approved Build 2013 (delivered v12) audio bytes."""
import argparse,hashlib,shutil,tempfile,zipfile
from pathlib import Path
ROOT="assets/obsidiannetwork/jarvis_audio/"
DIGEST="530b80dc67a26be85f041c58be0f9a324a6964a75fa84a88f1cf896780750cb7"
COUNT=2217

def checked(entries):
    h=hashlib.sha256()
    count=0
    for name,data in sorted(entries,key=lambda e:e[0]):
        p=Path(name)
        if p.is_absolute() or ".." in p.parts or "\\" in name:
            raise ValueError("invalid voice path")
        h.update(name.encode("utf8")+b"\0"+hashlib.sha256(data).digest())
        count+=1
    if count!=COUNT or h.hexdigest()!=DIGEST:
        raise ValueError(f"JARVIS v12 audio mismatch: {count} files, {h.hexdigest()}")
    print("V179_JARVIS_V12_EXACT_AUDIO_PASS",count,DIGEST)

def from_dir(path):
    return [(p.relative_to(path).as_posix(),p.read_bytes()) for p in path.rglob("*") if p.is_file()]

def from_jar(path):
    with zipfile.ZipFile(path) as z:
        return [(n[len(ROOT):],z.read(n)) for n in z.namelist() if n.startswith(ROOT) and not n.endswith("/")]

def save(entries,target):
    checked(entries)
    target.mkdir(parents=True,exist_ok=True)
    for name,data in entries:
        p=target/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    checked(from_dir(target))

def main():
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--artifact",type=Path)
    group.add_argument("--jar",type=Path)
    group.add_argument("--source",type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.artifact:
        with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(a.artifact) as z:
            jars=[n for n in z.namelist() if n.endswith(".jar") and not n.endswith("/")]
            if len(jars)==1:
                dest=Path(tmp)/"reference.jar"
                with z.open(jars[0]) as inp,dest.open("wb") as out:shutil.copyfileobj(inp,out)
                entries=from_jar(dest)
            else:
                # Renewed voice-only artifact. No unrelated files accepted.
                entries=[(n,z.read(n)) for n in z.namelist() if not n.endswith("/")]
    elif a.jar:entries=from_jar(a.jar)
    else:entries=from_dir(a.source)
    if a.output:
        if a.output.exists():shutil.rmtree(a.output)
        save(entries,a.output)
    else:checked(entries)
if __name__=="__main__":main()
