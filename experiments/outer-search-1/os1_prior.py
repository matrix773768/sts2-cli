"""Read-only, compact proposals data from completed self-play panels, never confirmation."""
from os1_env import *
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import gzip

SETS=['outer-rl-2/20261213-0001','outer-rl-3/20261214-0151','outer-rl-3/20261214-1657']


def extract(path):
    active()
    spec=read(path)
    tag=path.parent.name
    dest=JOB/'history'/(tag+'.json.gz')
    if dest.exists():
        return tag,len(read(dest)["rows"])
    rows=[]
    chain=sha256()
    for i,seed in enumerate(spec["seeds"]):
        if i%40==0:
            active()
        receipt=read(path.parent/f"{seed}.receipt.json")
        assert receipt["spec"]==spec["spec"] and receipt["seed"]==seed
        chain.update(bytes.fromhex(receipt["file"]["sha256"]))
        body=orjson.loads(gzip.decompress(open_pin(receipt["file"]).read_bytes()))
        w,=body["worlds"]
        if not w["resolved"]:
            continue
        assert w["full"] and w["seed"]==seed
        decisions={d["step"]:d for d in w['decisions']}
        choices={c[0]:c[5] for c in w['choices']}
        menus=[]
        for m in w["menus"]:
            d=m["decision"]
            if d['kind']!='card':
                continue
            s=m['public']
            cards={}
            for o in d['candidates']:
                p=o.get("projection")
                if p and "None" in o['action'] and len(p["deck"])==len(s["deck"]):
                    cards[o['id']]=['-',0]
                elif p and len(p['deck'])==len(s['deck'])+1:
                    card=p['deck'][-1]
                    cards[o['id']]=[card['kind'],card['level']]
            if len(cards)!=len(d['candidates']) or len(cards)<2 or ['-',0] not in cards.values():
                continue
            step=m['step']
            action=choices[step]
            if action not in cards or d["base"] not in cards:
                continue
            dec=decisions.get(step,{})
            probs=dec.get('probs') if dec.get("reason")=="sample" else None
            if probs is not None:
                assert len(probs)==len(cards) and dec["choice"]==action
            menus.append([s["act"],s["floor"],s["hp"]/s["max"],[c["kind"] for c in s["deck"]],
                list(cards.values()),list(cards).index(d["base"]),list(cards).index(action),probs])
        metric=w["metrics"]
        rows.append([seed,metric["clear2"],metric.get("reach2",0),metric["clear1"],menus])
    save(dest,dict(plan=pin(path),source_hash=chain.hexdigest(),rows=rows))
    return tag,len(rows)


def main():
    paths=[]
    for idx,region in enumerate(SETS):
        src=ASSET/'experiment-logs'/region/'panels'
        for path in sorted(src.glob('*/plan.json')):
            label=path.parent.name
            if not (path.parent/"result.json").is_file():
                continue
            prefixes=(('det-','train-','rep0-','rep1-','sample-','live-','extra-'),('mask-',),('weak','free','check-','repeat-','matrix-'))[idx]
            if label.startswith(prefixes):
                paths.append(path)
    assert len({p.parent.name for p in paths})==len(paths)
    fixed(JOB/'history/inputs.json',dict(plans=[pin(p) for p in paths]))
    with ProcessPoolExecutor(5) as pool:
        for entry in pool.map(extract,paths):
            print(entry,flush=True)


if __name__=='__main__':
    main()
