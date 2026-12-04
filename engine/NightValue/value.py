"""A32 natural experience production and original-architecture C-value fitting."""

import sys
import time
from collections import Counter

from contract import OUT, RAW, SPLITS, bindings, read, write
from h_runtime import Runtime, chunks, parallel, p, search_cost
from night_host import cpu


def collect(split,target,workers=14):
    start=time.perf_counter()
    spent=cpu()
    assert split in ('v_train','v_dev')
    origin,world_cap=SPLITS[split]
    rt=Runtime()
    root=RAW/'v-corpus'/split
    teacher=rt.assets['open']
    ct=Counter()
    saved=[]

    def block(first):
        receipt=root/f'{first}.json'
        if receipt.exists():
            record=read(receipt)
            assert record['teacher']==teacher and record['verified']
            return record
        jobs=[p.full(k,infer=True,extended=True) for k in range(first,min(first+8,origin+world_cap))]
        tick=time.perf_counter()
        actuated=rt.run('A',jobs)
        finished=time.perf_counter()
        values=[p.native.compact(w) for w in actuated]
        verified=p.tape_audit.verify(values,p.AUDIT)
        check=time.perf_counter()
        counts=Counter()
        for w,a in zip(actuated,verified,strict=True):
            counts.update(worlds=1,fights=len(w['settled']),C=sum(len(f['cs']) for f in w['settled']),
                          losses=sum(f['entry']-f['hp'] for f in w['settled']),death=sum(not f['win'] for f in w['settled']))
            counts[w['status']]+=1
            counts.update(search_cost(w))
        path=root/f'{first}.json.gz'
        write(path,values)
        record=dict(teacher=teacher,value=rt.assets['value'],engine=rt.assets['open'],data=bindings(path),
                    first=first,verified=True,counts=dict(counts),execution_s=finished-tick,audit_s=check-finished)
        write(receipt,record)
        return record

    for wave in chunks(list(range(origin,origin+world_cap,8)),workers):
        if ct['fights']>=target:break
        for block_info in parallel(block,wave,workers):
            ct.update(block_info['counts'])
            saved.append(block_info)
        snapshot=dict(split=split,target=target,counts=dict(ct),files=saved,teacher=teacher,
                      value=rt.assets['value'],wall=time.perf_counter()-start,cpu=cpu()-spent,
                      complete=ct['fights']>=target)
        write(OUT/f'v-{split}-{target}.json',snapshot)
        print('V',split,ct['worlds'],ct['fights'],ct['C'],round(snapshot['wall'],2),flush=True)
    assert ct['fights']>=target


def main(args):
    mode=args[0]
    if mode=='collect':
        collect(args[1],int(args[2]),int(args[3]) if len(args)>3 else 14)
    else:
        from value_fit import fit
        fit(int(args[1]),int(args[2]),int(args[3]))


if __name__=='__main__':
    main(sys.argv[1:])
