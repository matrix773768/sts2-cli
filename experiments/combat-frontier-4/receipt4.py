"""Separate cold replay and action validation. No calls to the production chooser."""
from cohort4 import *
from math import floor,ceil,isfinite
from collections import Counter
def away(y):return floor(y+0.5)if y>=0 else ceil(y-0.5)
def audit_path(y,t):
    stats=Counter();hist=[];risks=[]
    assert len(y['log'])==len(t['tape'])==len(t['fees'])
    for i,(p,j)in enumerate(zip(y['log'],t['tape'],strict=True)):
        board,menu,masked=p['state']
        assert j==p['a']and p['hp']==board['hp']and menu[j]==t['proof']['binding']['actions'][i]
        opts=[k for k,x in enumerate(menu)if k!=masked and 'DiscardPotion' not in x]
        if not opts:opts=[k for k in range(len(menu))if k!=masked]
        assert opts==[a for a,paid,v,x in p['rank']]
        assert all(isfinite(v)and menu[a]==x for a,c,v,x in p['rank'])
        best=min(p['rank'],key=lambda x:(away(x[2]*1e7),away(x[1]*1e7),x[0]))
        assert j==best[0] and abs(p['value']-best[2])<1e-8
        stats.update(moves=1,contested=int(len(opts)>1),forced=int(len(opts)==1),candidates=len(opts),multi=int(sum(x['hp']>0 for x in board['enemies'])>1))
        if i:
            prev=y['log'][i-1]['state'][0]
            if prev['turn']!=board['turn']:stats['redraw']+=1
            if prev['top']or prev['bottom']:
                n=lambda b:sum(k for _,k in b['bag'])
                if (prev['top'],prev['bottom'])==(board['top'],board['bottom'])and n(board)>n(prev):risks.append(i)
        ts=[*p['time']];assert sum(ts[1:])<=ts[0]
        for key,v in zip(['total','rules','joint','menu','other'],ts+[ts[0]-sum(ts[1:])]):stats[key]+=v
        for key,v in zip(['edges','leaves','menus','offers','reuse','renewal','cut','extra'],p['work']):stats[key]+=v
        hist.append(hashlib.sha256(orjson.dumps(p['state'])).hexdigest())
    stats['pins']=len(risks)
    return dict(stats=dict(stats),alerts=risks,hist=hist)
def jobs(kind):
    if kind=='trial':
        for j,r in enumerate(unpack()):
            for m in arms:yield j,r,m,[W/f'trial/{k}-{j}-{m}.gz'for k in (0,1)],HOST/f'proof/trial/{j}-{m}.gz'
    elif kind=='dry':
        for folder in ('dry','dryB'):
            if not (W/folder).exists():continue
            for j,r in enumerate(dev()):
                for m in arms:
                    f=W/f'{folder}/0-{j}-{m}.gz'
                    if f.exists():yield j,r,m,[f],HOST/f'proof/{folder}/{m}-{j}.gz'
def main(kind):
    attach();start=time.monotonic()
    with fac.closing(port.Host('confirm1',math=False))as h:
        for j,r,m,paths,target in jobs(kind):
            guard()
            if target.exists():assert get(target)['input']==digest(paths[0]);continue
            rec=[get(p)for p in paths]
            if any('error'in d for d in rec):print('incomplete',j,m,flush=True);continue
            assert all(o['r']==r for o in rec)
            z=rec[0];y=z['result']
            t=check(h,r,dict(y,entry=z.get('entry',y.get('entry'))))
            for o in rec:
                a=o['result']
                assert all(t[k]==a[k]for k in ['tape','settled','won'])
                if 'paid'in a:assert all(t[k]==a[k]for k in ['paid','fees','drink'])
                if m not in ('T','P'):
                    attest=audit_path(a,t)
                    if m!='B':
                        for v,w in zip(a['log'],y['log'],strict=True):
                            assert all(v['ledger'][k]==w['ledger'][k]for k in v['ledger'] if k!='ns')
                    assert all(v['rank']==w['rank']for v,w in zip(a['log'],y['log'],strict=True))
            if m not in ('T','P'):record(W/f'path/{kind}/{j}-{m}-{paths[0].parent.name}.gz',attest)
            record(target,dict(input=digest(paths[0]),same=[digest(p)for p in paths],result=t))
            if j%5==0 and m in ('F','a'):print(kind,j,round(time.monotonic()-start),flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:main(arg)
