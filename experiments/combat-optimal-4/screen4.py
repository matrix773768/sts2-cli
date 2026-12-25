from native4 import *
from metrics import *
from pool4 import pool
def panel():
    src=L/'combat-night-20261224/run01/pool/b2'
    f=src/'bound-v12/bound-32768.csv'
    assert hashfile(f)==read(src/'done.json')['files'][f.name]
    h=defaultdict(set);n=Counter()
    for r in csv.DictReader(f.open(encoding='utf-8-sig')):
        if (r['origin'],r['act'],r['room'])!=('od1-fresh','1','Normal'):continue
        h[r['enc']].add(r['world_key']);n[r['enc']]+=1
    assert set(h)==set(IDS)==set(pool())
    return dict(sha=hashfile(f),n=n,worlds={k:len(x)for k,x in h.items()})
def screen():
    put(K/'screen/panel.json',panel())
    lab=Lab();host.boot(K/f'screen/workers-{os.getpid()}')
    assert host.bb.config('P')==read(ONE/'lock.json')['cfg'][0]
    for i,name in enumerate(IDS):
        dest=K/f'screen/{i}.gz'
        if dest.exists():continue
        result=[]
        for s in range(1101,1105):
            for a in [0,1]:
                n=seed(s,i,a)
                item=dict(s=s,a=a,i=i,seed=n)
                f=lab.start(n);b=f['board']
                assert f['enc']==[name,'Normal',0]and b['hp']==64 and len(f['deck'])==11+a
                if s==1101:
                    st=tick(lab.p);ns=[];states={sha(raw(b))};draws=0
                    for j,k in enumerate(f['menu']):
                        u=lab(seed=n,actions=[j])[0]
                        if 'board'in u:states.add(sha(raw(u['board'])))
                        draws+=k=='E';ns.append(u)
                    item.update(first=f,children=ns,depth=1,states=len(states),branches=len(ns),reveals=draws,**elapsed(st,lab.p))
                try:
                    w,z=host.play(n,'P')
                    assert w['audit_root_public']['board']==b and w['world']==n and w['por']['cap']==192
                    x=slim(w)
                    v=lab(seed=n,init=True,actions=x['tape']);assert v[0]==f and 'settled' in v[-1]
                    assert v[-1]['settled']==x['end'][0][1] and len(v)==len(x['tape'])+1
                    hp=sum(max(0,j-k)for u in v[1:]for j,k in u['paid'])
                    item.update(status=x['status'],loss=hp,death=int(not x['end'][0][0]),rounds=1+sum(p['menu'][y]=='E' and 'board'in q for p,y,q in zip(v,x['tape'],v[1:])),seconds=z['wall'],tape=x['tape'],digest=sha(raw(v)),init=sha(raw(f)))
                except Exception as ex:item['failure']=repr(ex)[:300]
                result.append(item)
        put(dest,result)
        print(i,name,[(y.get('loss'),y.get('rounds'))for y in result],next((y['failure']for y in result if 'failure'in y),''),now(),flush=True)
    lab.close()
if __name__=='__main__':screen()
