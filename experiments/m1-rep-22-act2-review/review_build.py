"""Build a read-only native tape observer from the archived independent proof tree."""
import shutil

from review_job import HERE, HISTORY, open_pin, output, pin, read, save, sha
import act2_play  # Establish the archived native engine module paths.
from build21 import change, compile_native


def main():
    parent = HISTORY/"native-v3/artifact.json"
    artifact = read(parent)["act2_proof"]
    for ref in (artifact["binary"], *artifact["source"]):
        open_pin(ref)
    source = output()/"source"
    shutil.copytree(parent.parent/"proof-source",source)
    env = source/"src/environment.rs"
    before = "    pub fn visible_boss(&self) -> Option<&'static str> {"
    extra = '''    pub fn review_visible_boss(&self) -> Option<&'static str> {
        let run = &self.rm.run_state;
        run.current_act_map.as_ref()?.boss.as_ref()?;
        let index = usize::from(run.act_index).checked_sub(1)?;
        run.generated_rooms.get(index).map(|r| r.boss_id)
    }

    pub fn review_reward_faces(&self) -> Vec<Vec<public::CardFact>> {
        let run = &self.rm;
        let bundle = run.card_reward_bundles();
        (0..run.card_reward_options().len()).map(|i| {
            let single = [run.card_reward_options()[i]];
            let ids = bundle.map_or(&single[..],|cards|&cards[i][..]);
            ids.iter().map(|id| {
                let upgraded = bundle.is_none() && run.card_reward_upgraded_flags().get(i)==Some(&true);
                let mut card = sts2_core::build_card_for_version(*id,upgraded,run.run_state.game_version)
                    .expect("visible offer has a native card definition");
                if bundle.is_none() {
                    if let Some(enchantments) = run.card_reward_enchantments().get(i) {
                        card.enchantments = *enchantments;
                    }
                }
                public::CardFact::new(&card,card.local_cost().into())
            }).collect()
        }).collect()
    }

'''
    env.write_bytes(change(env.read_text("utf8"),before,extra+before).encode())
    replay = source/"src/bin/review_replay.rs"
    shutil.copyfile(HERE/"review_replay.rs",replay)
    manifest = source/"Cargo.toml"
    with manifest.open("ab") as stream:
        stream.write(b'\n[[bin]]\nname="review_replay"\npath="src/bin/review_replay.rs"\nrequired-features=["rep3-probe"]\n')
    exe=compile_native(manifest,"review_replay",4,output()/"target")
    save(output()/"artifact.json",dict(binary=pin(exe), parent=pin(parent), proof_parent=artifact["binary"],
        observer_source=sha(HERE/"review_replay.rs"), source=[pin(p) for p in (env,replay,manifest,source/"Cargo.lock")]))


if __name__=="__main__":
    main()
