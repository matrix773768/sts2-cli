"""Instrument an already frozen build. Repeat identical decisions with the memo disabled.
A separate Bellman backup reads only the physical parent charges and leaf price terms.
"""
from cohort3 import *
import second3,inspect
from collections import defaultdict
from receipt3 import away
def instrument(mod,proj):
    patch=second3.patch
    mod=patch(mod,'for k in 0..n{','for k in 0..n{ self.path.push(k);')
    mod=patch(mod,'if done||death{offer', '''if self.cfg.report{self.ends.push(json!({"node":self.path,"death":death,"done":done,
                "turn":b.turn,"hp":b.hp,"after":hp,"fee":paid,"act":format!("{:?}",s.f.view().menu[a]),
                "hand":b.hand.iter().map(|u|&u.kind).collect::<Vec<_>>(),"block":b.block,"energy":b.energy,
                "target":b.enemies.iter().map(|e|(e.hp,e.attack)).collect::<Vec<_>>()}));}
            if done||death{offer''')
    mod=patch(mod,'        }\n        self.path.pop();','            self.path.pop();\n        }\n        self.path.pop();')
    mod=patch(mod,'"forecast_turn":self.anchor.turn+1','''"forecast_turn":self.anchor.turn+1,
        "origin":if self.cfg.common{self.anchor}else{s.prior.as_ref().unwrap_or(b)},
        "board":b''')
    proj=patch(proj,'let mut values=Vec::with_capacity(law.len());','let mut values=Vec::with_capacity(law.len());')
    return mod,proj
def build():
    from third3 import revision
    src=inspect.getsource(second3.variant).replace("    code=inspect.getsource(assemble)","    mod,proj=instrument(*revision(mod,proj))\n    code=inspect.getsource(assemble)")
    env=dict(vars(second3),revision=revision,instrument=instrument)
    exec(src,env);env['variant']('witness')
def close(a,b):
    assert abs(a-b)<1e-7,(a,b)
def backup(t):
    children=defaultdict(lambda:defaultdict(dict))
    ends={}
    for row in t['detail']:
        if 'node'in row:
            *p,a,k=row['node'];q=children[tuple(p)][a]
            assert k not in q;q[k]=row
        else:
            assert tuple(row['path'])not in ends;ends[tuple(row['path'])]=row
    def recurse(p,first=False):
        if p in ends:
            x=ends[p];price=[]
            if not x['later']:
                assert x['total']==3
                return 3.,[]
            for (due,fee,tail,risk),quote in zip(x['prices'],x['later'],strict=True):
                close(fee+tail+risk,quote);price.append(fee+tail+risk)
            total=x['now']+st.mean(price)
            close(total,x['total']);return total,[]
        table=[]
        for a,b in children[p].items():
            assert sorted(b)==[0,1]
            future=[];fees=[];paths=[]
            for k,row in b.items():
                fee=row['hp']-max(0,row['after'])
                close(fee,row['fee']);fees.append(fee+5000*row['death'])
                q=p+(a,k)
                if row['death']or row['done']:v,tail=0.,[]
                else:v,tail=recurse(q)
                future.append(v);paths.append([list(q)]+tail)
            cost=st.mean(fees)+st.mean(future)
            table.append((away(cost*1e7),away(st.mean(fees)*1e7),a,cost,paths[0],paths[1]))
        chosen=min(table)
        if first:
            assert len(table)==len(t['rank'])and chosen[2]==t['a']
            for ac,paid,q,n in t['rank']:
                close(q,next(v[3]for v in table if v[2]==ac))
            return table
        return chosen[3],chosen[4]
    return recurse((),True)
def cases():
    yield from [(j,0)for j in [0,6,33,39]]
    yield 0,1
    for j in [37,35]:
        x=get(W/f'screen/k-{j}.gz')['result']
        yield j,next(i for i,q in enumerate(x['log'])if q['turn']==3 and len(q['rank'])>=2)
    picks=[]
    for j in range(47):
        x=get(W/f'screen/k-{j}.gz')['result']
        for i,q in enumerate(x['log']):
            scores=sorted(a[2]for a in q['rank'])
            if len(scores)>=2 and not q['work'][-1]and scores[1]-scores[0]<100:
                picks.append((scores[1]-scores[0],j,i))
    yield from [(j,i)for _,j,i in sorted(picks,reverse=True)[:2]]
def run(tag):
    out=[]
    with fac.closing(Planner('witness',W/f'witness/{tag}.log'))as h:
        for j,i in dict.fromkeys(cases()):
            x=get(W/f'screen/k-{j}.gz')
            for arm,cfg in [('F',F),('U',U),('I',dict(F,common=True)),('V',dict(F,erase=True)),('R',variants['r'])]:
                dst=W/f'witness/{j}-{i}-{arm}.gz'
                if not dst.exists():
                    q=dict(**port.req(x['r']),force=x['result']['tape'][:i],stop=i+1,options=cfg,save=True,check=True)
                    a=measure(h,q)['log'][i]
                    b=measure(h,dict(q,detail_at=i,options=dict(cfg,proof=True)))['log'][i]
                    record(dst,dict(cached=a,expanded=b))
                raw=get(dst);a=raw['cached'];b=raw['expanded']
                if arm=='F':
                    assert a['rank']==x['result']['log'][i]['rank'] and a['work']==x['result']['log'][i]['work']
                assert a['rank']==b['rank']and a['a']==b['a']
                decoded=backup(b);paths={str(p[2]):p[4:]for p in decoded}
                f=W/f'witness/{j}-{i}-{arm}-paths.gz'
                if not f.exists():record(f,paths)
                rank=sorted(t[2]for t in a['rank'])
                out.append(dict(j=j,i=i,m=arm,winner=a['a'],value=a['value'],margin=rank[1]-rank[0],moves=len(a['rank']),
                  hits=a['work'][4],extra=a['work'][-1],edges=a['work'][0],expanded=b['work'][0],leaves=a['work'][1],rebuilt=b['work'][1]))
            print(j,i,flush=True)
    table('WITNESS',out)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:run(sys.argv[1])
