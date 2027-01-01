"""Separate public inputs and labels. Rebuild using sealed F11 snapshots, never access a holdout."""
from mechanisms12 import steps
from panels12 import *
from native12 import battle
import net12 as net
import numpy as np
from functools import lru_cache
import itertools
@lru_cache(1024)
def ctx(k):return net.static(battle(k)['public']['deck'])
def arrays(name,rows):
    columns=defaultdict(list);inputs=[];deck=[];qs=[];keys=[];stat=Counter()
    def flush():
        if not inputs:return
        x,z,q=net.pack(inputs,deck,qs)
        for k,a in zip(('x','z','q'),(x,z,q)):columns[k].append(a)
        inputs.clear();deck.clear();qs.clear()
    t=time.perf_counter()
    for meta,b,q,extra in rows:
        keys.append(meta)
        inputs.append(b);deck.append(ctx(meta[0]));qs.append(q)
        for k,y in extra.items():columns[k].append(y)
        stat[meta[1]]+=1
        if len(inputs)>=128:
            flush()
            if len(keys)%2048==0:print(name,len(keys),flush=True);guard(False)
    flush()
    dest=W/'inputs'/name
    summary={}
    for k,values in columns.items():
        if k in ('x','q','z'):
            if k!='z':
                cap=max(x.shape[1] for x in values)
                values=[np.pad(x,((0,0),(0,cap-x.shape[1]),(0,0)))if x.shape[1]<cap else x for x in values]
            a=np.concatenate(values)
        else:a=np.array(values,dtype=np.float32)
        assert len(a)==len(keys)and np.isfinite(a).all()
        f=io.BytesIO();np.save(f,a,allow_pickle=False);put(dest/(k+'.npy'),f.getvalue())
        summary[k]=[a.shape,a.nbytes]
    save(dest/'keys.gz',keys)
    stats=dict(n=len(keys),counts=stat,size=summary,seconds=time.perf_counter()-t)
    save(dest/'shape.json',stats)
    print(name,stats,flush=True)
def sources(group):
    for g,p in [('N','native/N'),('N','native/S'),('G','native/G'),('V','native/Vtrain'),('T','rep')]:
        files=sorted((old.W/p/group).glob('*.gz'),key=lambda v:sig([12031,v.stem]))
        # T-only subsample is fixed before any training. Whole roots, separate outputs.
        if g=='T':files=files[:160 if group=='train' else 28]
        for f in files:yield g,read(f)
def ledger(row):
    cuts=row['cuts'];total=0;used=0;offset=[]
    for cut in cuts:
        at=cut['i']
        while used<at:
            total+=sum(max(0,a-b)for a,b in row['trail'][used][1]);used+=1
        offset.append(total+sum(max(0,a-b) for a,b in row['trail'][at][1][:cut['before']]))
    offset.append(sum(max(0,a-b) for _,ev in row['trail'] for a,b in ev))
    return offset
def process(row,i,pay,detail):
    cuts=row['cuts'];b=cuts[i]['c'];out=[];mask=[];targets=[];tm=[];y=row['end']
    for count in (1,2,4):
        j=min(i+count,len(cuts));live=j<len(cuts)
        u=cuts[j]['c'] if live else None
        hp=u['hp'] if u else y;cost=pay[j]-pay[i];heal=hp-b['hp']+cost
        pw=dict(u['powers'])if u else {}
        pots=len(u['potions'])if u else 0
        # Actual opportunity: at least one payable attack at the next observation.
        obs=cuts[j].get('d')if live else None
        attacks=payable(dict(b=obs['board'],m=obs['menu'],masked=obs['mask'])) if obs else set()
        there=any(c['kind'] in attacks and c['card_type']=='Attack' for c in obs['board']['hand'])if obs else False
        selfpay=received=0;incoming=Counter();known=False
        if detail:
            frames=detail['trail'];first=cuts[i]['i'];last=cuts[j]['i']if live else len(frames)-1
            events=list(frames[first]['events'])
            for v in frames[first+1:last+1]:
                for _,e in v['cuts']:events.extend(e)
                if not live or v['i']<last:events.extend(v['events'])
            for v in events:
                if v[0]=='rep9d_hp':
                    amount=max(0,v[1]-v[2])
                    if v[3].startswith('card:'):selfpay+=amount
                    if v[3].startswith('intent:'):received+=amount
                if v[0]=='player'and v[4].startswith('enemy:'):incoming[v[4][6:]]+=max(0,v[6])
            known=selfpay+received==cost
        out.append([cost/25,heal/15,hp/80,int(live),selfpay/12,received/25,pw.get('Strength',0)/8,
            pw.get('Vigor',0)/10,(u['energy'] if u else 0)/4,pots/3,float(there),(y-hp)/60,pw.get('DemonForm',0)/5])
        mask.append([1,int(heal>=0),1,1,int(known),int(known),int(live),int(live),int(live),int(live),int(bool(obs)),1,int(live)])
        ys=[];ms=[]
        for t in range(net.MAXT):
            if t>=len(b['enemies'])or not alive(b['enemies'][t]):
                ys.append([0]*3);ms.append([0]*3);continue
            e=b['enemies'][t];name=e['kind'];r=u['enemies'][t] if u and len(u['enemies'])>t else None
            same=bool(r and r['kind']==name and alive(r))
            distinct=sum(x['kind']==name for x in b['enemies'])==1
            dmg=e['hp']-r['hp'] if same else e['hp']
            ys.append([max(0,dmg)/100,incoming[name[11:-2]]/30,int(same)])
            ms.append([int(same and dmg>=0),int(detail is not None and distinct),1])
        targets.append(ys);tm.append(ms)
    return dict(stage=out,zm=mask,target=targets,tm=tm)
def value(group):
    for g,v in sources(group):
        k=v['id'];detail=read(W/f'natural/{group}/{k}.gz')['full']if g=='N'else None
        for row in v['rows']:
            pay=ledger(row)
            for i,x in enumerate(row['cuts']):
                b=x['c'];key=sig(b)
                meta=[k,g,v['donor'],v['root'],row['a'],row['u'],i,key]
                yield meta,b,queries(b),dict(y=row['end']/80,**process(row,i,pay,detail))
def ability(group):
    ref={r['root']:r for r in read(W/f'labels/{group}.gz')}
    for v in steps(group):
        for r in v['records']:
            b=r['nodes'][0]['b'];c=r['c'];q=queries(c);root=sig(b)
            rows=ref[root]['rows']
            label=[answer(a,d)for a,d in zip(q,rows,strict=True)]
            for stage,obs in [('C',c),('D',b)]:
                yield [v['id'],stage,v['donor'],root,r['start'],sig(obs)],obs,q,dict(f=label)
    for p in sorted((W/f'mechanism/{group}').glob('*')):
        v=read(p);b=v['nodes'][0]['b'];q=[Q(*x)for x in v['qs']]
        label=[answer(a,d)for a,d in zip(q,v['ans'],strict=True)]
        # Extra typed example replaces the canonical toTop slot only in the mechanism group.
        if len(q)>net.NQ:
            q[10]=q.pop();label[10]=label.pop()
        yield [v['id'],'M',v['donor'],p.stem,len(v['prefix']),sig(b)],b,q,dict(f=label)
def pairs(group):
    # P4 predicts before the common EndTurn, at a public, deterministic M boundary.
    proof=[];q=paired_question(False);origin=paired_question(True)
    with closing(Probe())as pr:
        for p in sorted((W/f'pairs/{group}').glob('*.gz')):
            v=read(p);r=v['r'];k=r['id']
            z=[];d=[]
            for i,a in enumerate(r['actions']):
                root=pr(k,r['prefix']+a[:-1])['nodes'][0]
                assert root['m'][a[-1]]=='EndTurn'
                b=root['b'];assert b['enemies'][0]['kind']==r['target']
                trial=[]
                for x in v['z']:
                    if x['side']!=i or not x['world']:continue
                    if x['arrived'] and x['nodes'][0]['b']['enemies'] and x['nodes'][0]['b']['enemies'][0]['kind']==r['target']:
                        y=evaluate(x['nodes'],[q])[0]
                        amt=y['value'];best=moves(x['nodes'],y['best']) if amt is not None else None
                    else:amt=best=None
                    trial.append([x['world'],x['key'],x['arrived'],amt,best])
                assert len(trial)==8
                m=weighted([(1/8,amt is not None,amt or 0)for _,_,_,amt,_ in trial])[0]
                d.append(m)
                z.append([sig(b),trial])
                yield [k,r['kind'],r['donor'],p.stem,i],b,[origin],dict(m=[m[0],m[1]/20,m[2]/400])
            proof.append(dict(root=p.stem,donor=r['donor'],kind=r['kind'],target=r['target'],a=r['actions'],trials=z,
                delta=[a-b for a,b in zip(*d)],contract=list(origin)))
    save(W/f'p4_{group}.gz',proof)
if __name__=='__main__':
    guard()
    for mode in sys.argv[1:]:
        for g in ('dev','train'):arrays(mode+'_'+g,globals()[mode](g))
