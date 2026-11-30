"""Assemble FW4A in an independent build tree from the archived FW1 collector."""
import shutil
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'m1-core-fw1'
WORLD=HERE.parents[2]


def replace(source, old, new):
    if source.count(old)!=1: raise ValueError(old)
    return source.replace(old,new)


def main():
    build=Path(sys.argv[1]).resolve()
    original=WORLD/'fw1-build'
    if build==original or original in build.parents: raise ValueError('Choose a separate build directory')
    marker=build/'fw4a-build.marker'
    if build.exists() and any(build.iterdir()) and not marker.exists():
        installed=build/'spire-engine/src/bin/fw4a.rs'
        if build!=WORLD/'fw4a-build' or not installed.is_file() or installed.read_bytes()!=(HERE/'fw4a.rs').read_bytes():
            raise ValueError('Use an empty directory or an existing FW4A build')
    build.mkdir(exist_ok=True)
    marker.touch()
    for name in ('Cargo.toml','Cargo.lock','crates','spire-engine'):
        dst=build/name
        if not dst.exists():
            src=original/name
            if src.is_dir(): shutil.copytree(src,dst)
            else: shutil.copyfile(src,dst)
    lib=build/'spire-engine/src'
    (lib/'environment.rs').write_text((original/'spire-engine/src/environment.rs').read_text(encoding='utf8')+
        '\n'+(HERE/'bindings.inc.rs').read_text(encoding='utf8'),encoding='utf8')
    bin_dir=lib/'bin'
    shutil.copyfile(HERE/'probe.rs',bin_dir/'fw4_probe.rs')
    shutil.copyfile(HERE/'rest.rs',bin_dir/'fw4_rest.inc')
    features=(BASE/'features.rs').read_text(encoding='utf8')
    features=replace(features,'encode(o:&Observation)','encode(o:&Observation, targets:Option<&[Option<usize>]>)')
    features=replace(features,'r.deck.get(idx){card(&mut v,"modify",c);}',
        'r.deck.get(targets.map_or(idx, |t| t[i].expect("visible target"))){card(&mut v,"modify",c);}')
    (bin_dir/'fw4_features.inc').write_text(features,encoding='utf8')
    shutil.copyfile(HERE/'fw4a.rs',bin_dir/'fw4a.rs')


if __name__=='__main__':main()
