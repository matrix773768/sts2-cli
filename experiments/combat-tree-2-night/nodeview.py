"""Portable standard-library reader for TREE-2/DEV nodes. No donor data needed."""
import argparse,gzip,hashlib,json,subprocess
from pathlib import Path
from collections import Counter
def raw(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(x).hexdigest()
def state(obj):
    assert set(obj)=={'x','zones'}and len(obj['x'])==768 and len(obj['zones'])==3
    assert all(len(b)==32 for b in obj['zones'])
    words=[int(b,16)for b in obj['zones']]
    return words+list(bytes.fromhex(obj['x']))
def close(x,y):assert abs(x-y)<=1e-7,(x,y)
def validate(row):
    f=row['input'];z=row['evidence'];p=z['incoming'];v=z['menu']
    assert row['version']=='TREE2.public.1' and set(f)=={'code','opening','decision'}
    assert len(f['code'])==3+6*f['code'][1]
    for a in ['opening','decision']:
        q=state(f[a]);assert len(q)==387 and q[124]==0
    assert row['id']==digest(raw([f,p,v]))[:24]
    assert 0<p['reach']<=p['local']+1e-8 and p['local']<=p['group_mass']+1e-8<=1.0000001
    assert 0<=p['group_pending']<=p['group_mass']+1e-8 and p['group_size']>=1
    assert p['via']>=0 and p['paid_path_mean']>=p['via']-1e-7
    assert row['protocol']['target']=='future paid HP, positive debits, before healing'
    if not v:
        assert z['stratum']=='proxy'and z['value']is None and row['repayment']is None
        return
    assert len(v)>=2
    for i,a in enumerate(v):
        assert i==a['index'] and 0<len(a['commands'])<=16 and all(0<=b<=255 for b in a['commands'])
        assert a['source']in ('tree','terminal','unchanged.G1')
        if a['source']!='tree':
            close(a['price0'],a['price']);close(a['tree_payment'],a['prepaid'])
        if a['terminal']:
            close(a['price'],a['prepaid']);close(a['mass']['terminal'],1)
        close(sum(a['mass'].values()),1)
        close(a['tree_payment']+a['forecast'],a['price'])
        assert all(-1e-8<=b<=1.00000001 for b in a['mass'].values())
        assert a['lo']>=a['prepaid']-1e-7 and a['price']>=a['lo']-1e-7
        assert a['hi']is None or a['price']<=a['hi']+1e-7
        assert a['depth']==len(a['reach']) and all(-1e-8<=b<=t+1e-8 for t,b in zip([1]+a['reach'],a['reach']))
    for tag,name,ix in [('value','price','choice'),('initial','price0','first')]:
        close(z[tag],v[z[ix]][name]);close(z[tag],min(a[name]for a in v))
    prices=row['repayment'];assert prices['n']>0
    for name in ['G1','Tree']:
        assert len(prices[name])==len(v)
        for b,a in zip(prices[name],v,strict=True):
            assert b>=a['prepaid'] and (not a['terminal']or b==a['prepaid'])
def replay(row,proc,n,iterations):
    f=row['input'];protocol=row['protocol'];v=row['evidence']['menu']
    if not v:return
    packet=['reeval',*f['code'],*state(f['opening']),*protocol['vector'],*state(f['decision']),len(v)]
    for a in v:
        actions=bytes(a['commands'])
        packet.extend((int.from_bytes(actions,'little'),len(actions)))
    shifts=[int(digest(raw([protocol['ticket_domain'],row['id'],j]))[:15],16)for j in range(n)]
    packet.extend((n,3,*shifts))
    proc.stdin.write(' '.join(map(str,packet))+'\n');proc.stdin.flush()
    vals=[];cost={};k=0
    for line in proc.stdout:
        key,*args=line.split()
        u=list(map(int,args))
        if key=='Z':break
        if key=='A':
            a=v[u[0]];assert k==u[0] and u[1]==a['prepaid']
            close(u[2]/1000,a['price0'])
            assert u[3:6]==[a['draw'],a['turn'],a['terminal']]
            k+=1
        if key=='Y':
            i,j,t,y,steps,last=u
            assert (i,j,t) not in cost
            cost[i,j,t]=y;vals.append(u)
    else:raise ValueError('short host response')
    assert k==len(v) and len(cost)==n*2*k
    if not n:return
    z=row['repayment'];take=[i for i in range(n)if all(cost[i,j,t]>=0 for t in range(2)for j in range(k))]
    if iterations=='all':
        assert n==z['draws']and len(take)==z['n'] and digest(raw(vals))==z['fingerprint']
        for t,key in enumerate(('G1','Tree')):
            for j,b in enumerate(z[key]):close(sum(cost[i,j,t]for i in take)/len(take),b)
    else:assert digest(raw(vals))==z['first_ticket']
def read(path):
    opener=gzip.open if path.suffix=='.gz'else open
    with opener(path,'rt',encoding='utf8')as f:
        for line in f:yield json.loads(line)
def inspect_file(path,engine=None,model=None,iterations='first',only=None):
    assert __debug__
    p=None;counts=Counter();ids=set()
    try:
        for row in read(Path(path)):
            if only is not None and row['id']!=only:continue
            validate(row)
            assert row['id']not in ids
            ids.add(row['id']);counts[row['evidence']['stratum']]+=1
            if engine and row['repayment']:
                if p is None:
                    exe=Path(engine).resolve(strict=True);weights=Path(model).resolve(strict=True)
                    assert digest(exe.read_bytes())==row['protocol']['reader']
                    assert digest(weights.read_bytes())==row['protocol']['model']
                    p=subprocess.Popen([exe,weights],stdin=-1,stdout=-1,text=True)
                n={'all':row['repayment']['draws'],'first':1,'menu':0}[iterations]
                replay(row,p,n,iterations)
        assert ids
    finally:
        if p is not None:
            p.stdin.close();assert p.wait(timeout=30)==0
    return dict(counts)
if __name__=='__main__':
    x=argparse.ArgumentParser()
    x.add_argument('path');x.add_argument('--engine');x.add_argument('--model');x.add_argument('--id',dest='only')
    x.add_argument('--iterations',choices=['menu','first','all'],default='first')
    print(inspect_file(**vars(x.parse_args())))
