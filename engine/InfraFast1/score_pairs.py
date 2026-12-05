"""Audit actual per-candidate scores and bind each row to its archived public menu."""
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from threading import Barrier

from batch_study import inputs,server
from batch_client import Client
from fast1_paths import OUT,RAW,save


def source_menus(data):
    cache={}
    result={}
    for ident,(table,idx,groups,ref),(hp,terminal,choice) in data:
        key,num=ident.split('/')
        arm,seed=key.split('-')
        if key not in cache:
            envelope=json.loads(gzip.decompress((RAW/'acceptance'/arm/'original'/f'{seed}.json.gz').read_bytes()))
            scored=[m for m in envelope['menus'] if 'chosen' in m or 'score_only' in m]
            cache[key]=[(m,vs) for m,vs in zip(scored,envelope['scores'],strict=True)
                        if any(o['end'].get('terminal') is not True for o in m['options'])]
        m,old=cache[key][int(num)]
        ends=[o['end'] for o in m['options']]
        assert hp==[b['hp'] for b in ends] and terminal==[b.get('terminal') is True for b in ends]
        take=iter(ref.tolist())
        assert old==[h if t else h-next(take) for h,t in zip(hp,terminal)]
        assert m.get('chosen',m.get('score_only'))==choice
        result[ident]=dict(step=m['step'],deployed='chosen' in m,actions=[o['actions'] for o in m['options']],
            endpoints=[hashlib.sha256(json.dumps(b,sort_keys=True,separators=(',',':')).encode()).hexdigest() for b in ends],
            reference=old,reference_choice=choice)
    return result


def main():
    data=inputs()
    sources=source_menus(data)
    summary={}
    for dev in ('cpu','cuda'):
        name='score-pairs-'+dev
        with server(dev,8,350,2,False,16,name) as pipes:
            ready=Barrier(16)
            def submit(lane):
                client=Client(pipes[lane])
                rows=[]
                try:
                    ready.wait(timeout=60)
                    for ident,(tab,idx,g,y),(hp,terminal,orig) in data[lane::16]:
                        observed=iter(client.forward(tab,idx,g,y).tolist())
                        scores=[h if t else h-next(observed) for h,t in zip(hp,terminal)]
                        live=[i for i,t in enumerate(terminal) if not t or hp[i]>0] or list(range(len(hp)))
                        rank=lambda v:sorted(live,key=v.__getitem__,reverse=True)
                        order=rank(scores)
                        src=sources[ident]
                        old_order=rank(src['reference'])
                        rows.append(dict(id=ident,**src,service=scores,service_order=order,reference_order=old_order,
                                    flip=orig!=order[0],gap=scores[order[0]]-scores[order[1]] if len(order)>1 else None,
                                    equal=scores==src['reference']))
                    return rows
                finally:
                    client.close()
            with ThreadPoolExecutor(16) as pool:
                rows=sorted((r for group in pool.map(submit,range(16)) for r in group),key=lambda r:r['id'])
        raw=RAW/(name+'.json.gz')
        raw.write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode(),6,mtime=0))
        flips=[r for r in rows if r['flip']]
        summary[dev]=dict(menus=len(rows),scores=sum(len(r['reference']) for r in rows),
            unequal=sum(not r['equal'] for r in rows),flips=len(flips),example=next(iter(flips),None),
            file=raw.name,sha256=hashlib.sha256(raw.read_bytes()).hexdigest())
    save(OUT/'score-pairs.json',summary)


if __name__=='__main__':
    main()
