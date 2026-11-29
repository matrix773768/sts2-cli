"""Validate frozen worlds, family disjointness, resources and nested data prefixes."""
import time
from collections import Counter
from common import *
from produce import seed
def main():
    t=time.perf_counter()
    cards={k:i for i,k in enumerate(sorted(previous.RULES))}
    def key(r):
        return bytes(sorted(cards[c["id"]] for c in r["spec"]["deck"]))
    summaries={};sets={};all_seeds=set();test=set();test_near=set()
    for split in ("dev","confirm","train"):
        fam=set();exact=set();conditions=set();status=Counter();sources=Counter()
        labels=screen=selected=candidates=steps=0;one_edit=set();max_loss=-1000;min_loss=1000
        selected_hist=Counter()
        for path in sorted(E.glob(f"{split}-*.gz")):
            batch=read(path);picked=set(batch["chosen"]);roots=batch["broad"]+[r for r in batch["candidates"] if r["id"] in picked]
            ids={r["id"]:r for r in roots}
            candidate_map={r["id"]:r for r in batch["candidates"]}
            nscreen=3 if split=="train" else 4
            deaths=Counter(r["root"] for r in batch["screen"] if r["status"]=="Defeat")
            resolved=Counter(r["root"] for r in batch["screen"] if r["status"] in ("Victory","Defeat"))
            eligible={i for i in candidate_map if resolved[i]==nscreen and 0<deaths[i]<nscreen}
            assert picked<=eligible
            if split=="train":assert picked==eligible and len(batch["labels"])==1000
            else:assert batch["eligible"]==len(eligible)
            selected_hist[f"{len(eligible)}/{len(picked)}"]+=1
            for r in roots:
                k=key(r);fam.add(r["family"]);exact.add(k);s=r["spec"]
                conditions.add((tuple(sorted((cards[c["id"]],c["upgrade"]) for c in s["deck"])),s["hp"],s["max_hp"],s["encounter"]))
                assert not s["potions"] and not s["relics"] and previous.MP.isdisjoint(c["id"] for c in s["deck"])
                if split!="train":
                    test.add(k);test_near.update(k[:i]+k[i+1:] for i in range(len(k)))
                elif k in test or k in test_near or any(k[:i]+k[i+1:] in test or k[:i]+k[i+1:] in test_near for i in range(len(k))):
                    one_edit.add(k)
            for phase in ("labels","screen"):
                seen=Counter()
                for r in batch[phase]:
                    i=r["root"];j=seen[i];seen[i]+=1
                    tag=split+("-screen" if phase=="screen" else "-ref" if split!="train" else "-target" if i in picked else "-broad")
                    assert r["seed"]==seed(tag,i,j) and r["seed"] not in all_seeds
                    all_seeds.add(r["seed"])
                    if phase=="labels":
                        labels+=1;steps+=r["steps"] or 0;sources[ids[i]["source"]]+=1
                        status[r["status"]]+=1
                        if r["status"]=="Victory":
                            loss=ids[i]["spec"]["hp"]-r["end"];min_loss=min(min_loss,loss);max_loss=max(max_loss,loss)
                        if r["status"]=="Defeat":assert r["end"]<=0
                if phase=="screen":assert set(seen)==set(candidate_map) and all(v==nscreen for v in seen.values())
                elif split!="train":assert set(seen)==set(ids) and all(v==batch["reps"] for v in seen.values())
            selected+=len(picked);screen+=len(batch["screen"]);candidates+=len(batch["candidates"])
        sets[split]=fam
        summaries[split]=dict(root_families=len(fam),unique_decks_ignoring_upgrades=len(exact),unique_conditions=len(conditions),
            labels=labels,screen_worlds=screen,selected=selected,candidates=candidates,selection_counts=selected_hist,sources=sources,
            status=status,steps=steps,victory_loss_range=[min_loss,max_loss],train_near_eval_ignoring_upgrades=len(one_edit))
    assert not sets["train"]&(sets["dev"]|sets["confirm"]) and not sets["dev"]&sets["confirm"]
    save(E/"data-audit.json",dict(splits=summaries,unique_world_seeds=len(all_seeds),seconds=time.perf_counter()-t))
if __name__=="__main__":main()
