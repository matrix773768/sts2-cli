"""Actual consecutive external menus. Every prefix has its own native input."""
from domain11 import *
from rp_query8 import (source,qualify,menu_windows,region,ALL,makeq,preview,bind,endpoint,enemies,
                       fast,ST8,FIX,DES,LIB,PLAN,SOURCE,put5,ProcessPoolExecutor)
from rp_origins7 import collect,identity
from tree10 import *
from collections import Counter
import time,gc

PR=NINE/'results'
R=HERE/'results'
PILOTS=[2125954322,2136718523,2122583499,2134557202]
def prefix(u,d):
    cap=u['menus'][:d]
    assert len(cap)==d
    return dict(u,id=f"{u['seed']}-{u['act']}-d{d}",kind=f"d{d}",menus=cap,tape=u['tape'][:cap[-1]['step']])
def terms(u):
    return [m['history'] for m in u['menus']]
def variants(w,act):
    rows=menu_windows(w,act)
    ans=[]
    for j in range(len(rows)-2):
        part=rows[j:j+3]
        if len({m['floor'] for _,m in part})!=3:continue
        ans.append((j,rows))
    return ans

def decide_window(w,seed,pos):
    roots=[];candidates={}
    for act in (1,2,3):
        rows=[x for x in w['rows'] if x['ov_pre']['act']==act]
        if not rows:continue
        items=variants(w,act)
        roots.append(dict(act=act,region=region(rows[0]['ov_pre']),eligible=len(menu_windows(w,act)),
                          windows=len(items)))
        if items:candidates[act]=items
    preferred=(1,2,3,2,1,2)[pos%6]
    if not candidates:return roots,preferred,None
    a=preferred if preferred in candidates else min(candidates,key=lambda act:sig(['eleven-act',seed,act]))
    j,rows=min(candidates[a],key=lambda z:sig(['eleven-window',seed,a,z[0]]))
    return roots,preferred,(rows[j][0],[m for _,m in rows[j:j+3]])

def check_prefix(u,moves):
    q,actor=makeq(u,list(moves),ALL[u['region']][0],'full','probe11/'+u['id'],0)
    root=preview(u['seed'],q)
    if 'rejected' in root:raise ValueError(root['rejected'])
    bind(u,moves,root,q)
    return sig(root)

def root_one(task):
    role,s,pos,horizon=task
    fn=LIB/f'{s}.json.gz'
    if fn.exists():return fast(fn)['summary']
    gate(400000000)
    start=time.monotonic()
    problems=[]
    summary=dict(seed=s,role=role,position=pos,root=[],status='no_origin',reason='',chosen=None)
    if role=='pilot':
        ref=pin(SEVENTH/f'origins/dev/{s}.json.gz')
        assert s in fast(SEVEN/'results/partition.json.gz')['partition']['order']['dev']
    else:
        d=read(SOURCE/role/f'{s}.json')
        assert d['split']==sha(PLAN) and d['seed']==s
        if 'file' not in d:
            summary['reason']=d.get('error','technical')
            put5(fn,dict(summary=summary,problems=[]))
            return summary
        ref=d['file']
    orig=fast(open_pin(ref))
    assert orig['verified'] and orig['identity']==FIX and orig['seed']==s
    w=orig['world']
    roots,pref,selected=decide_window(w,s,pos)
    summary.update(root=roots,preferred=pref,status='no_window',ref=ref,terminal=orig['status'])
    if selected:
        row,menus=selected
        summary.update(chosen=[m['step'] for m in menus[:3]],status='excluded')
        for h in range(1,min(len(menus),horizon)+1):
            u=source(s,role,ref,w,row,menus[:h])
            u.pop('public')
            u=prefix(u,h)
            reason=qualify(u)
            if reason:
                summary['reason']=str(reason)
                break
            if problems:assert problems[-1]['menus']==u['menus'][:-1]
            assert all(m['act']==u['act'] and m['history'] in range(4) for m in u['menus'])
            if h<=3:
                try:
                    u['native']=[check_prefix(u,m) for m in seq(h)]
                except (ValueError,AssertionError) as e:
                    summary['reason']='preflight '+str(e)[:300]
                    break
            problems.append(u)
            if h>=3:
                summary.update(status='accepted',length=h,act=u['act'],region=u['region'])
        if len(problems)<3:problems=[]
    summary.update(wall=time.monotonic()-start)
    put5(fn,dict(summary=summary,problems=problems))
    return summary

def recover(role,seeds,workers,horizon):
    gate(1000000000)
    stamp=time.monotonic()
    if role!='pilot':collect(workers,[role])
    with ProcessPoolExecutor(workers) as pool:
        summaries=list(pool.map(root_one,[(role,s,i,horizon) for i,s in enumerate(seeds)]))
    print('sources',len(summaries),Counter(r['status'] for r in summaries),Counter(r.get('act') for r in summaries),
          'seconds',time.monotonic()-stamp,flush=True)
    return summaries

def pack(role,seeds):
    table=[];db={}
    for s in seeds:
        obj=fast(LIB/f'{s}.json.gz')
        r=obj['summary']
        assert r['seed']==s and r['role']==role
        table.append(r)
        for u in obj['problems']:
            assert u['id'] not in db
            db[u['id']]=u
    return dict(role=role,subjects=table,db=db)
def lockfile(role):
    return DES/f'{role}-lock.json.gz'
def paper(role):
    return DES/f'{role}-roots.json.gz'

def write_roots(role,seeds,workers,horizon):
    fn=paper(role)
    if not fn.exists():
        assert not lockfile(role).exists()
        recover(role,seeds,workers,horizon)
        print(put5(fn,pack(role,seeds)),flush=True)
    else:assert fast(fn)==pack(role,seeds)

if __name__=='__main__':
    assert sys.argv[1]=='pilot'
    write_roots('pilot',PILOTS,4,3)
