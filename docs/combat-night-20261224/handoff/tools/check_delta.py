"""Offline reconciliation only. Read three sorted JSONL[.gz] streams.
Each row is [canonical_relative_name, volume_and_file_id, allocated_bytes].
Use exactly the same stable case-preserving path keys in all streams.
Account for one physical file only once: use its least path across all hard links.
Only single-link physical files may appear in the deletion receipts.
Inventory generators must separately verify all aliases and protected hashes.
"""
import argparse, gzip, json
from pathlib import Path
def records(file):
    last=''
    op=gzip.open if file.suffix=='.gz' else open
    with op(file,'rt',encoding='utf-8-sig') as f:
        for i,s in enumerate(f,1):
            path,uid,size=json.loads(s)
            if not (isinstance(path,str) and path>last and isinstance(uid,str) and uid
                    and type(size) is int and size>=0):
                raise ValueError(f'invalid or non-increasing key {file} at {i}')
            yield path,uid,size
            last=path
def reconcile(before,after,receipts):
    streams=[iter(records(p)) for p in (before,after,receipts)]
    head=[next(it,None) for it in streams]
    result=dict(before=0,after=0,removed=0,removed_bytes=0,added=0,added_bytes=0,
                resized=0,resized_delta=0,errors=0,examples=[])
    while any(head):
        key=min(t[0] for t in head if t)
        rows=[t if t and t[0]==key else None for t in head]
        old,new,bill=rows
        for i,t in enumerate(rows):
            if t: head[i]=next(streams[i],None)
        result['before']+=old[2] if old else 0
        result['after']+=new[2] if new else 0
        if bill and (bill!=old or new):
            issue='incorrect receipt or path still present'
        elif old and not new and not bill:
            issue='unreceipted loss'
        elif old and new and old[1]!=new[1]:
            issue='identity changed'
        else:
            if bill:
                result['removed']+=1
                result['removed_bytes']+=bill[2]
            elif not old:
                result['added']+=1
                result['added_bytes']+=new[2]
            elif new[2]!=old[2]:
                result['resized']+=1
                result['resized_delta']+=new[2]-old[2]
            continue
        result['errors']+=1
        if len(result['examples'])<12: result['examples'].append([issue,key])
    result['scope_net']=result['before']-result['after']
    if not result['errors'] and result['scope_net']!=result['removed_bytes']-result['added_bytes']-result['resized_delta']:
        raise ValueError('balance mismatch')
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('before','after','receipts'): p.add_argument(k,type=Path)
    a=p.parse_args()
    r=reconcile(a.before,a.after,a.receipts)
    print(json.dumps(r,ensure_ascii=True))
    raise SystemExit(1 if r['errors'] else 0)
