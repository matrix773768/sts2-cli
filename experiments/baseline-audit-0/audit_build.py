"""Add one audit-only stop after the native first-boss settlement."""
import shutil

from audit_entry import ASSET, open_pin, output, pin, read, save
from act2_query import Standard  # Initializes the frozen build-tool paths.
from build21 import change, compile_native


def main():
    original=ASSET/"experiment-logs/rep22-act2-0/native-v3"
    artifact=original/"artifact.json"
    parent=read(artifact)
    for p in (parent["binary"],parent["act2_proof"]["binary"],*parent["source"]):
        open_pin(p)
    tree=output()/"source"
    shutil.copytree(original/"source",tree)
    collector=tree/"src/bin/collect.rs"
    before='if won_stage==1 && !through_act2 {break "Boss1Clear".into();}'
    after='if won_stage==1 && (!through_act2 || job["audit_stop_after_act1"]==true) {break "Boss1Clear".into();}'
    collector.write_bytes(change(collector.read_text("utf8"),before,after).encode())
    cargo=tree/"Cargo.toml"
    cargo.write_bytes(change(cargo.read_text("utf8"),'name="rep22_act2_0"','name="baseline_audit_act1"').encode())
    binary=compile_native(cargo,"baseline_audit_act1",4,output()/"target")
    save(output()/"artifact.json",dict(parent=pin(artifact),binary=pin(binary),
         proof=parent["act2_proof"]["binary"],stop_only=True,
         changed=[pin(collector),pin(cargo)],before=before,after=after))


if __name__=="__main__":
    main()
