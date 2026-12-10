"""Add the visible current-act Boss to the opt-in card-only controller message."""
import shutil

from r1_entry import ASSET, RANK0, open_pin, output, pin, read, save
from act2_query import Standard  # Initializes the inherited compile-tool paths.
from build21 import change, compile_native

BOSS_CODE = '''
    pub fn rank1_public_boss(&self) -> Option<&'static str> {
        let state = &self.rm.run_state;
        if !matches!(state.act_index, 1|2) {
            return None;
        }
        state.current_act_map.as_ref()?.boss.as_ref()?;
        state.generated_rooms.get(usize::from(state.act_index) - 1).map(|rooms| rooms.boss_id)
    }

'''


def main():
    source=RANK0/"rollout-wire-v1"
    artifact=source/"artifact.json"
    parent=read(artifact)
    for ref in (parent["binary"],parent["proof"],*parent["source"]):
        open_pin(ref)
    tree=output()/"source"
    shutil.copytree(source/"source",tree)
    env=tree/"src/environment.rs"
    text=change(env.read_text("utf8"),"    pub fn visible_boss(&self)",BOSS_CODE+"    pub fn visible_boss(&self)")
    env.write_bytes(text.encode())
    collector=tree/"src/bin/collect.rs"
    text=change(collector.read_text("utf8"),'"pure":spire_engine::outer_value::rank_pure_card(&d,&frame,&ov_decision)',
        '"boss":d.environment().rank1_public_boss(),\n                        "pure":spire_engine::outer_value::rank_pure_card(&d,&frame,&ov_decision)')
    collector.write_bytes(text.encode())
    cargo=tree/"Cargo.toml"
    cargo.write_bytes(change(cargo.read_text("utf8"),'name="rep23_rank_card"','name="rep23_rank1_card"').encode())
    exe=compile_native(cargo,"rep23_rank1_card",4,output()/"target")
    inspector=read(RANK0/"confirm-v1/result.json")["proof"]
    open_pin(inspector)
    save(output()/"artifact.json",dict(parent=pin(artifact),binary=pin(exe),proof=parent["proof"],
             inspector=inspector,source=[pin(p) for p in (collector,env,cargo,tree/"Cargo.lock")]))


if __name__=="__main__":
    main()
