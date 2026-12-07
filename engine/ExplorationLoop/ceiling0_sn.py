"""Build and probe the unmodified official SpireHost on its pinned game assembly."""
from hashlib import sha256
from pathlib import Path
import os
import shutil
import subprocess
import sys
from time import perf_counter, time_ns

from ceiling0_paths import DEPS, OUT, RAW, REPO, pin, save

GAME=Path.home()/"Desktop/STEAM/steamapps/common/Slay the Spire 2"
EXPECTED="ddceb87905b6096deb7be975922e24a53992453675df26df545b1c46b1826c5d"
FLAGS=134216475
HOST_FLAGS_24=33553179
CLR9=REPO.parent/"sts2-cli/logs/m0-v5/dotnet9/dotnet.exe"


def advisor_encoder(root):
    origin=DEPS/"advisor-v1.7.4/mod/HostSrc"
    refs=[]
    for line in (origin/"SOURCES.sha256").read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        expected,name=line.split(maxsplit=1)
        p=origin/name
        raw=p.read_bytes().replace(b"\r\n",b"\n")
        assert sha256(raw).hexdigest()==expected,name
        out=root/name
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(raw)
        refs.append(pin(out))
    protocol=root/"SpireHost.Obs/Protocol/ProtocolServer.cs"
    text=protocol.read_text(encoding="utf8")
    prior="| ResetFlag.Calc4Truth;"
    assert text.count(prior)==1
    protocol.write_text(text.replace(prior,"| ResetFlag.Calc4Truth | ResetFlag.Calc5Truth | ResetFlag.Calc6Truth;"),
                        encoding="utf8")
    save(OUT/"sn-encoder-port.json",dict(official_sources=refs,upstream_index=pin(origin/"SOURCES.sha256"),
         host_patch=pin(protocol),scope="Advisor vendored public encoder and native Host RESET acknowledgement of Calc5 and Calc6"))


def call(name,args,cwd,env,timeout=115):
    path=RAW/"sn"/(name+"-"+str(time_ns())+".log")
    path.parent.mkdir(parents=True,exist_ok=True)
    t=perf_counter()
    with path.open("wb") as log:
        try:
            r=subprocess.run([str(v) for v in args],cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,
                             creationflags=subprocess.CREATE_NO_WINDOW,timeout=timeout)
            code=r.returncode
        except subprocess.TimeoutExpired:
            code=124
    return dict(code=code,wall=perf_counter()-t,log=pin(path))


def host(mode):
    exact=mode in {"official9","advisor9"}
    source=DEPS/"v2.2"/"host"
    root=source if mode=="official9" else DEPS/("v2.2-host-"+mode)
    if root!=source and not root.is_dir():
        shutil.copytree(source,root,ignore=shutil.ignore_patterns("out","bin","obj"))
        if mode=="advisor9":
            advisor_encoder(root)
    if not exact:
        for path in (root/"Directory.Build.props",root/"tools/Publicizer/Publicizer.csproj"):
            s=path.read_text(encoding="utf8")
            old="<TargetFramework>net9.0</TargetFramework>"
            if old in s:
                assert s.count(old)==1
                path.write_text(s.replace(old,"<TargetFramework>net10.0</TargetFramework>"),encoding="utf8")
    dotnet=Path("C:/Program Files/dotnet/dotnet.exe")
    runner=CLR9 if exact else dotnet
    flags=[] if exact else ["-p:TargetFramework=net10.0"]
    env=dict(os.environ,DOTNET_CLI_HOME=str(RAW/"dotnet-home"),DOTNET_CLI_TELEMETRY_OPTOUT="1",MSBUILDDISABLENODEREUSE="1")
    steps={}
    def run(name,args,timeout=115):
        entry=call(mode+"-"+name,args,root,env,timeout)
        steps[name]=entry
        save(OUT/("sn-host-"+mode+".json"),dict(mode=mode,official_game="v0.114.0",target_game="v0.113.0",
             same_physical_engine=False,steps=steps))
        return entry["code"]==0
    if not (root/"game/fair-localization-eng.json").is_file():
        if not run("prepare",[sys.executable,"tools/prepare_game_dir.py",GAME],100):
            return
    assert pin(root/"game/sts2.dll")["sha256"]==EXPECTED
    offline=DEPS/"nuget" if exact else RAW/"empty-nuget-source"
    offline.mkdir(exist_ok=True)
    common=["-c","Release","--source",offline,"-m:1","-nodeReuse:false","-p:UseSharedCompilation=false","-p:NuGetAudit=false",*flags]
    if not (root/"publicized/sts2.dll").is_file():
        if not run("publicizer-build",[dotnet,"build","tools/Publicizer/Publicizer.csproj",*common],210):
            return
        dll=root/"out/bin/Publicizer/release/Publicizer.dll"
        if not run("publicize",[runner,dll,root/"game/sts2.dll",root/"publicized/sts2.dll","--expect-sha256",EXPECTED]):
            return
    if not run("host-build",[dotnet,"build","SpireHost/SpireHost.csproj",*common],300):
        return
    app=root/"out/bin/SpireHost/release/SpireHost.dll"
    if not app.is_file():
        raise FileNotFoundError(app)
    base=[runner,app]
    opts=["--game-dir",root/"game","--vocab-dir",root/"vocab"]
    source_catalog=DEPS/"advisor-v1.7.4/vocab/catalog.json"
    if not (root/"vocab/catalog.json").is_file():
        shutil.copyfile(source_catalog,root/"vocab/catalog.json")
    if not run("boot",[*base,"--boot",*opts]):
        return
    out=RAW/"sn"/mode
    out.mkdir(parents=True,exist_ok=True)
    needed=FLAGS if mode=="advisor9" else HOST_FLAGS_24
    run("leak",[*base,"obs","--leak-test","--runs","2","--every","3","--reset-flags",str(needed),*opts],190)
    run("audit",[*base,"obs","--selftest","--quick","--cases","audit,protocol,leak",*opts],190)
    save(OUT/("sn-host-"+mode+".json"),dict(mode=mode,official_game="v0.114.0",target_game="v0.113.0",
         same_physical_engine=False,steps=steps,host=pin(app),game=pin(root/"game/sts2.dll")))


if __name__=="__main__":
    host(sys.argv[1])
