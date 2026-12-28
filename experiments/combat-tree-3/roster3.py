"""Reuse only admitted Act I prefixes. No suffix is passed to the experiment."""
from env3 import *
def rows(group):
    return get(B/f'admission/{group}.gz')['rows']
def select(group,room,n,used):
    old=set()
    if group!='pilot':
        hist=get(B/f'{group}/selection.gz')
        old.update(r['index'] for r in hist['normal']+hist['weak'])
        old.update(r['i']for r in hist['real'])
    a=[]
    for r in sorted(rows(group),key=lambda v:(v['index']in old,number('tree3',room,v['entry']))):
        if r['room']!=room or r['master']in used:continue
        used.add(r['master']);a.append(dict(r,used5=r['index']in old,source=group))
        if len(a)==n:break
    assert len(a)==n,(group,room,n,len(a))
    return a
def coords(row):
    i=row['index']
    r=get(B/'native-registry.gz')['rows'][i]
    assert row['master']==r['master'] and row['seed']==r['seed']
    assert r['role']==('tune' if row['source']=='pilot'else row['source'])
    f=get(B/f'prefix/{i}.gz')
    assert f['seed']==r['seed']
    return dict(seed=f['seed'],prefix=f['actions'][:row['offset']],init=True)
def verify():
    pins()
    t=base()
    assert digest(B/'native-registry.gz')=='343eda33a1cb56030d7a8700de13bacbbb1099e41a221bb0dd96bb33cb8cbd8f'
    reg=get(B/'native-registry.gz')['rows']
    block=LOG/t.access.NIGHT/'roles.gz'
    assert digest(block)==get(B/'origin.json')['roles']
    roles=get(block)
    assert len(roles['do_not_open'])==4864 and len(t.access.load_dev())==8192
    denied={str(i)for group in roles.values()for r in group for i in r[2:]}
    seen=set()
    for r in reg:
        ids=set(str(r[k])for k in ['seed','master','low32','canon'])
        assert len(ids)==4 and not ids&(denied|seen)
        seen.update(ids)
    return dict(registry=digest(B/'native-registry.gz'),roles=digest(block),unique=len(seen))
def plan():
    used=set()
    data={'pilot':select('pilot','Normal',24,used)}
    # The second tune case has Pommel Strike, select its other opening too if
    # needed for mechanism-only diagnostics. Never include this in inference.
    assert len(used)==24
    a=get(B/'native-registry.gz')['rows']
    for name,n in [('transfer',64),('review',32)]:
        data[name]=select(name,'Normal',n,used)
    data['weak']=select('transfer','Weak',10,used)+select('review','Weak',6,used)
    assert all(a[r['index']]['master']==r['master']for group in data.values()for r in group)
    return data
def registrations():
    checks=verify()
    data=plan()
    for k,v in data.items():
        print(k,len(v),sum(x['used5']for x in v),Counter(x['enc']for x in v))
    print(save('roster.gz',dict(data=data,checks=checks,controls='Native Normal B1 - original E58, paid shared wins, HP=0 on loss; world mean over original + three paired_world tickets. No replacements. 64 transfer + 32 review. Weak 16 separate. 24 tune for engineering only; withhold transfer/review results until frozen. Historical prefixes or models already studied. Not a fresh independent sample.',time=now())))
def ticket(r,j):return number('T3.native.external',r['entry'],j)if j else 0
def pilots():
    reg=verify()
    a=select('pilot','Normal',24,set())
    print(save('tune.gz',dict(rows=a,checks=reg,at=now())))
    print([(j,r['index'],r['enc'],r['pots'],[k for k in r['cards']if k in ('PommelStrike','ShrugItOff','BattleTrance','Pillage','BurningPact')])for j,r in enumerate(a)])
if __name__=='__main__':globals()[sys.argv[1]]()
