"""Fetch published release weights in integrity-checked chunks without sending credentials."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
from time import time
from urllib.parse import urlsplit

from ceiling0_paths import DEPS, OUT, cutoff, pin, save

RELEASES={
    "v1.1":(785588035,"ironclad-4m-ema.pt",16749425,"f652eacc14079fd54ddf5cd87c6db50f4d8c3f682fec120c2fc5b5f3e42143cb"),
    "v2.2":(832953034,"IRONCLAD-s49r4-h18-v97070-ema.pt",81839619,"c79ee4cafc1fa5939378eabb4855670184c4fb885fea640bbd6e367475a60222"),
}
SLICE=1024*1024


def temporary_cdn(api):
    q=subprocess.run(["curl.exe","--silent","--show-error","--max-time","20","-D","-","-o","NUL","-H",
                      "Accept: application/octet-stream",api+f"?ceiling={time():.3f}"],capture_output=True,check=True)
    location=re.search(rb"(?mi)^location:\s*([^\r\n]+)",q.stdout)
    if not location:
        raise RuntimeError("Official asset API did not return its HTTPS CDN redirect")
    url=location.group(1).decode()
    u=urlsplit(url)
    if u.scheme!="https" or u.hostname not in {"release-assets.githubusercontent.com","objects.githubusercontent.com"}:
        raise ValueError("Unexpected release asset host")
    return url


def download(tag):
    key,name,total,want=RELEASES[tag]
    dest=DEPS/name
    if dest.is_file():
        assert pin(dest)["sha256"]==want
        return pin(dest)
    api=f"https://api.github.com/repos/YuuLuo/spirenet/releases/assets/{key}"
    folder=DEPS/(tag+"-parts")
    folder.mkdir(parents=True,exist_ok=True)
    prefix=dest.with_name(dest.name+".part")
    size=prefix.stat().st_size if prefix.is_file() else 0
    url=temporary_cdn(api)
    def take(start):
        end=min(start+SLICE,total)-1
        part=folder/f"{start:08}.bin"
        if part.exists() and part.stat().st_size==end+1-start:
            return part
        temp=part.with_suffix(".part")
        if end<size:
            with prefix.open("rb") as f:
                f.seek(start)
                temp.write_bytes(f.read(end+1-start))
        else:
            headers=part.with_suffix(".headers")
            key_type=f"content-range: bytes {start}-{end}/{total}"
            for _ in range(3):
                left=cutoff("run")-time()
                if left<45:
                    raise TimeoutError("Safety cutoff before starting more release slices")
                q=subprocess.run(["curl.exe","--fail","--silent","--show-error","--location","--max-time",str(min(220,int(left)-10)),
                    "--range",f"{start}-{end}","-D",str(headers),"-o",str(temp),url],capture_output=True)
                if q.returncode==0 and temp.stat().st_size==end+1-start and key_type in headers.read_text().lower():
                    break
            else:
                raise IOError(f"{tag} failed byte range {start}-{end}; retained completed slices")
        temp.replace(part)
        return part
    with ThreadPoolExecutor(24 if tag=="v2.2" else 12) as pool:
        parts=list(pool.map(take,range(0,total,SLICE)))
    tmp=dest.with_suffix(".verified-writing")
    h=sha256()
    with tmp.open("wb") as out:
        for path in parts:
            data=path.read_bytes()
            out.write(data)
            h.update(data)
    if h.hexdigest()!=want or tmp.stat().st_size!=total:
        raise ValueError("Release SHA-256 did not match; checkpoint remains unadmitted")
    tmp.replace(dest)
    return dict(pin(dest),url=api,expected=want,tag=tag)


if __name__=="__main__":
    tag=sys.argv[1]
    r=download(tag)
    save(OUT/("weights-"+tag+".json"),r)
    print("Verified public Ironclad weights",r,flush=True)
