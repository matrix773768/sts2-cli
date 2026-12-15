"""A separate conditional backend. Swap only the native shuffle stream."""
import rp_forge as forge
from cradle import *
from rp_run import put,pin,open_pin

ISOLATED="shuffle"


def build():
    check()
    root=JOB/ISOLATED
    engine=pin(JOB/VERSION/"backend.json")
    old="rs.rng=RunRngSet::new_for(rs.game_version,key);"
    new="rs.rng.shuffle=RunRngSet::new_for(rs.game_version,key).shuffle;"
    assert forge.CHAIN.count(old)==1
    forge.CHAIN=forge.CHAIN.replace(old,new)
    for lane in ("proof","live"):
        if not (root/(lane+".json")).exists():
            forge.build(ISOLATED,lane)
        a=read(root/(lane+".json"))
        b=read(JOB/VERSION/(lane+".json"))
        for one,two in zip(a["files"],b["files"],strict=True):
            expected=open_pin(two).read_text(encoding="utf8")
            # The inherited standard assay has its own stream assignment. Leave it intact.
            actual=open_pin(one).read_text(encoding="utf8")
            if open_pin(one).name=="outer_build.rs":
                assert expected.endswith(forge.CHAIN.replace(new,old))
                expected=expected.removesuffix(forge.CHAIN.replace(new,old))+forge.CHAIN
            assert actual==expected
    open_pin(engine)
    forge.seal(ISOLATED)
    print(put(root/"instrument.json",dict(code=sha(HERE/"rp_shuffle_build.py"),previous=engine,
         backend=pin(root/"backend.json"),change=new,original=old)))


if __name__=="__main__":
    build()
