"""Extract only the public Boss-entry evidence from the frozen shard encoding."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import hashlib
import re
import zlib

import orjson

from audit_analysis import ARMS, EXPECTED, ORIGINS, decomposition, get_arm, grouped_stats, seed_stats
from audit_entry import ASSET, PANELS, output, read, save


SEED=re.compile(rb'"seed":([0-9]+),"arms":\{')
LABELS={label.encode():name for name,labels in ARMS.items() for label in labels} | {b"Direct":None}
ARM=re.compile(rb'"(' + b"|".join(sorted(LABELS,key=len,reverse=True)) + rb')":\{')
TERMINAL=re.compile(rb',"status":"([^"]+)","steps":([0-9]+),"tape":')


def extract(data,start,end):
    ov_fights=data.index(b'"ov_fights":',start,end)
    fights=orjson.loads(data[ov_fights+len(b'"ov_fights":'):data.index(b',"picks":',ov_fights,end)])
    stop=data.index(b'"ov_end":',start,ov_fights)
    end_state=orjson.loads(data[stop+len(b'"ov_end":'):ov_fights-1])
    status=TERMINAL.search(data,ov_fights,end)
    assert status is not None
    milestone_at=data.find(b'"act2_milestones":',start,stop)
    if milestone_at>=0:
        milestones=orjson.loads(data[milestone_at+len(b'"act2_milestones":'):
                                   data.index(b',"all_card_picks":',milestone_at,stop)])
        mark=milestones["boss1"]
    else:
        mark=None
    if not mark:
        assert status[1] in (b"Death",b"Boss1Clear")
    actual={"status":status[1].decode(),"steps":int(status[2]),"ov_end":end_state,"ov_fights":fights,
            "act2_milestones":{"boss1":mark}}
    public_at=data.index(b'"ov_pre":',ov_fights,end)
    public=orjson.loads(data[public_at+len(b'"ov_pre":'):data.index(b',"post":',public_at,end)])
    assert public["boss"]
    actual["rows"]=[{"ov_pre":public}]
    return seed_stats(dict(verified=True,world=actual))


def part(task):
    labels,part,check=task
    ref=part["raw"]
    path=ASSET/ref["path"]
    packed=path.read_bytes()
    assert hashlib.sha256(packed).hexdigest()==ref["sha256"],path
    data=zlib.decompress(packed,31)
    seeds=list(SEED.finditer(data))
    assert [int(s[1]) for s in seeds]==part["seeds"],path
    result={}
    for i,seed in enumerate(seeds):
        until=seeds[i+1].start() if i+1<len(seeds) else len(data)
        arms=list(ARM.finditer(data,seed.end(),until))
        assert {a[1] for a in arms}==labels,(path,seed[1])
        chosen={}
        for j,arm in enumerate(arms):
            if LABELS[arm[1]] is not None:
                end=arms[j+1].start() if j+1<len(arms) else until
                chosen[LABELS[arm[1]]]=extract(data,arm.end(),end)
        assert len({(r["region"],r["boss"]) for r in chosen.values()})==1
        result[int(seed[1])]=chosen
    if check:
        full={row["seed"]:{a:seed_stats(get_arm(row,a)) for a in ARMS} for row in orjson.loads(data)}
        assert full==result,path
    return result


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--workers",type=int,default=2)
    cli.add_argument("--panel",choices=ORIGINS)
    args=cli.parse_args()
    panels=[args.panel] if args.panel else list(ORIGINS)
    stats={}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for panel in panels:
            manifest=ORIGINS[panel]
            records=read(manifest)["parts"]
            labels={a[0 if panel=="outer4" else 1].encode() for a in ARMS.values()}
            if panel=="outer4":
                labels.add(b"Direct")
            jobs=[(labels,p,i%32==0) for i,p in enumerate(records)]
            rows={}
            for n,result in enumerate(pool.map(part,jobs),1):
                assert not rows.keys() & result.keys()
                rows.update(result)
                if n%32==0 or n==len(jobs):
                    print(panel,n,len(jobs),flush=True)
            assert sorted(rows)==list(range(PANELS[panel][0],sum(PANELS[panel])))
            stats[panel]=rows
            save(output()/f"{panel}-seeds.json.gz",rows)
    groups={panel:grouped_stats(rows) for panel,rows in stats.items()}
    for panel,g in groups.items():
        assert tuple(g["all"]["arms"][a]["clear"] for a in ARMS)==EXPECTED[panel]
    save(output()/"historical-seeds.json.gz",stats)
    summary=dict(historical=groups)
    if len(groups)==2:
        summary["panel_decomposition"]=decomposition(groups["outer4"],groups["act2"])
    save(output()/"summary.json",summary)


if __name__=="__main__":
    main()
