"""Read only the public mechanism crate and benchmark sources from the pinned GitHub archive."""
from host import REPO,OUT
import urllib.request,tarfile,json,shutil
from pathlib import PurePosixPath
SHA="4fccb0e1718041f56368b93ffb83af4d0a231eed"
dest=REPO.parent/"sts2-assets/engine-builds/infra-fast-spireborn"
def fetch():
    dest.mkdir(exist_ok=True)
    with urllib.request.urlopen("https://codeload.github.com/ullnorse/spireborn/tar.gz/"+SHA, timeout=35) as response,tarfile.open(fileobj=response,mode="r|gz") as archive:
        for f in archive:
            rel=PurePosixPath(*PurePosixPath(f.name).parts[1:])
            name=str(rel)
            if not f.isfile() or ".." in rel.parts or rel.is_absolute():continue
            if not (name in {"Cargo.toml","Cargo.lock","LICENSE","docs/perf.md","docs/specs/perf-plan.md","docs/research/rln24-sim-speed-review.md","docs/research/rln25-collect-speed.md"} or (name.startswith(("crates/sts2-core/","crates/sts2-bench/","crates/sts2-macros/")) and (name.endswith((".rs",".toml",".json",".tsv",".txt",".bin"))))):continue
            if f.size>6_000_000:continue
            path=dest.joinpath(*rel.parts);path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("wb") as out:shutil.copyfileobj(archive.extractfile(f),out)
    print("fetched",SHA)
if __name__=="__main__":fetch()
