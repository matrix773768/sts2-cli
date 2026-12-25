"""Fresh reader for both decision ledgers and keyed FULL evidence. No policy or evaluator imports."""
import orjson,gzip,hashlib,sys,statistics,time,csv,io,random,math
import numpy as np
from pathlib import Path
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent
W=next(x for x in H.parents if (x/'sts2-rep').is_dir())
A=W/'sts2-assets/experiment-logs'
D=A/'combat-deep-lethal-1/run01'
R=W/'sts2-rep'
sys.path.insert(0,str(R/'experiments/combat-night-20261224'))
import chancecheck
def raw(v):return orjson.dumps(v,option=orjson.OPT_SORT_KEYS|orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY)
def sha(v):return hashlib.sha256(v).hexdigest()
def sig(v):return sha(raw(v))
def fh(p):return sha(p.read_bytes())
def read(p):return orjson.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes())
def record(p,x):
    y=x if type(x)==bytes else raw(x)
    if p.suffix=='.gz':y=gzip.compress(y,mtime=0)
    if p.exists():assert p.read_bytes()==y
    else:
        with p.open('xb')as f:f.write(y)
    return sha(y)
def walk(p):
    done=read(p/'done.json');assert done['start']==fh(p/'start.json')
    rows={}
    for m,h in done['files'].items():
        f=p/'parts'/(m+'.gz');assert fh(f)==h
        q=read(f);assert q['start']==done['start']
        for i,z in q['rows']:
            assert i not in rows;rows[i]=(m,z)
    assert sorted(rows)==list(range(len(rows)))
    return [rows[i]for i in range(len(rows))]
def audit_plan(tag):
    p=D/tag;spec=read(p/'start.json');v=read(p/'frozen.gz');roots=read(D/spec['roster'])[:len(v)]
    assert spec['root_hash']==sig(roots)
    by=walk(p);ct=Counter();keys=set();timings=[];meta=[]
    for i,((m,r),s)in enumerate(zip(by,roots,strict=True)):
        assert r==v[i]and r['m']==m==s['row']['world_key']
        f=p/'plan'/f'{i}.gz';assert r['h']==fh(f)
        data=read(f);a=data['receipt'];assert data['source']==sig(s)and data['lock']==fh(p/'start.json')
        assert a['goal']==s['target'] and a['pub']==s['pub']and a['force']==s['force']and a['ref']==(i in spec['ref'])
        assert s['pub']['step']==len(s['force'])
        obs=s['pub'];row=s['row']
        assert a['kid']==(1<<32)+int(sig(['DL1/quote',a['stamp']])[:15],16)
        menus=a['menus'];book=a['book'];arms=a['arms'];params=spec['param']
        assert set(arms)==set(['P','W','Eval','Plan','Blind']+(['Ref']if a['ref']else []))
        for k,z in menus.items():
            assert z['submission']['public']==obs and not a['cost'][k]['actor']
            if k in ('P','W'):
                t=z['submission']
                assert r['arms'][k]==(t['committed']or[t['lead']])
        assert arms['P']['order']==[0] and arms['P']['j']==0
        for k in ['Plan','Blind']:
            assert arms[k]['order']==arms['Eval']['order']+a['novel'][k]
        if a['ref']:assert all(set(u['order'])<=set(arms['Ref']['order'])for u in arms.values())
        actions={}
        for j,q in enumerate(book):
            matches=[o for z in menus.values()for o in z['options']if o['actions']==q['seq']]
            if q['stop']=='barrier':
                assert any(v.get('event')=='unknown_draw' and v['prefix'] and v['prefix']+[v['reveal_action']]==q['seq']for z in menus.values()for v in z.get('prefixes',[]))
            elif q['stop']!='lead':assert any(o['end']==q['end']for o in matches)
            for h,x in enumerate(a['cells'][j]):
                assert x['h']==h and x['j']==j
                assert x['key']==int(sig(['night/D2/planning/v1',a['stamp'],h])[:15],16)
                keys.add(x['key']);ct['cells']+=1
                if 'score'not in x:ct['rejected']+=1;continue
                assert x['tape'][:len(q['seq'])]==q['seq'] and len(x['score'])==2
                for history,decision in x['info']:
                    assert actions.setdefault(history,decision)==decision
                    ct['continuation_actions']+=1
                if q['stop']=='C':assert x['leaves'][0]==q['end']
                for b in x['leaves']:assert b['phase']=='PlayerTurnStart'
                if 'hp'in x and len(x['leaves'])<2:assert x['score'][-1]==x['hp']
                ct.update(dict(physical=x['charge']['physical'],search=x['charge'].get('moves',0)))
        ct['public_histories']+=len(actions)
        for k,z in arms.items():
            assert r['arms'][k]==z['seq']==book[z['j']]['seq']and z['j']in z['order']
            if k in ('P','W'):continue
            n=params['kr']if k=='Ref'else params['k']
            ys={}
            for j in z['order']:
                c=a['cells'][j][:n];assert len(c)==n
                if all('score'in x for x in c):
                    ys[j]=np.array([x['score'][-1]-params['potion']*x['drink']-(4 if x.get('win')is False else 0)for x in c])
            best=0;threshold=params['margin']
            if 0 in ys:
                for j in z['order'][1:]:
                    if j not in ys:continue
                    dif=ys[j]-ys[0]
                    test=dif.mean()-params['noise']*(dif.std(ddof=1)/math.sqrt(n)if n>1 else 0.)
                    floor=params.get('lead',0) if book[0]['stop']=='lead' and book[j]['stop']!='win' else 0
                    if test>max(floor,threshold):best=j;threshold=test
            assert best==z['j']
        ct['ref']+=int(a['ref']);ct['roots']+=1
        ct['generated']+=int(bool(a['novel']['Plan']));ct['changed']+=int(r['arms']['Plan']!=r['arms']['P'])
        ct['reverse']+=int(r['arms']['Plan']!=r['arms']['Eval'])
        chosen=arms['Plan']['j'];novel=chosen in a['novel']['Plan']
        assert s['committed']==r['arms']['P']
        ct['extra_selected']+=int(novel)
        novel=novel and not book[chosen]['in_P']
        ct['new_selected']+=int(novel);ct['new_vs_W']+=int(novel and not book[chosen]['in_W'])
        timings.append({k:sum(q.values()) for k,q in a['times'].items()})
        meta.append([i,novel,book[chosen].get('same_P_lead'),book[chosen].get('in_W'),a['goal']['source'],len(menus['P']['options'])])
    costs={k:[float(np.mean(v)),*np.percentile(v,[50,95]).tolist()] for k in sorted({a for u in timings for a in u}) for v in [[y[k]/1e6 for y in timings if k in y]]}
    report=dict(verified=fh(p/'frozen.gz'),counts=ct,cost_ms=costs,keys=record(p/'keylist.gz',sorted(keys)),meta=record(p/'origin.gz',meta),reader=fh(Path(__file__)))
    record(p/'verified.json',report);print(tag,ct,costs)
def settle(s,receipt):
    v=receipt['value']
    if not v['verified']:
        assert v['status']=='ActionLimit';return None
    q=dict(s,row=dict(s['row'],seed=v['seed']))
    x=chancecheck.confirm(q,0,receipt)
    w=v['world'];f=w['settled'][0];snaps=w['night'];t=s['pub']['board']['round']
    assert v['seed']==w['world']and s['pub']['step']==len(s['force'])
    j=len(s['force']);events=[a[2]for a in f['actions'][j:]]
    last=snaps[-1];r=last['board']['round'];ending=events[-1].startswith('EndTurn')
    kill=('now'if r==t and not ending else 'transition'if r==t else 'next'if r==t+1 and not ending else 'late')if f['win']else 'death'
    return [x['finish'],int(f['win']),sum(a.startswith('DrinkPotion')for a in events),sum(a.startswith('DiscardPotion')for a in events),kill,
            len(events),x['choices'],x['cpu'],x['physical'],x['price'],x['b'],x['c'],x['d']]
def audit_full(tag):
    t0=time.monotonic();p=D/tag;s=read(p/'start.json');q=D/s['plan'];v=read(q/'verified.json')
    assert v['verified']==s['pinned']==fh(q/'frozen.gz')and v['keys']==fh(q/'keylist.gz')
    keys=set(read(q/'keylist.gz'));initial=len(keys)
    roster=read(q/'frozen.gz');src=read(q/'start.json');roots=read(D/src['roster'])[:len(roster)]
    assert sig(roots)==src['root_hash']
    c=Counter();table=[]
    for i,((m,files),r,plan)in enumerate(zip(walk(p),roots,roster,strict=True)):
        assert len(files)==s['conditions']and m==r['row']['world_key']==plan['m']
        group=[]
        for h,digest in enumerate(files):
            f=p/'raw'/str(i)/(str(h)+'.gz');assert fh(f)==digest
            x=read(f);assert x['index']==i and x['condition']==h and x['plan']==plan['h']and x['origin']==sig(r)
            assert x['key']==int(sig(['DL1/full/v1',s['domain'],r['row']['entry_key'],i,h])[:15],16)and x['key']not in keys
            keys.add(x['key']);raws=x['receipts']
            assert set(x['initial'])==set(x['final'])==set(plan['arms'])
            assert len({tuple(u['seq'])for u in raws})==len(raws)
            results=[settle(r,u)for u in raws]
            c['physical']+=len(raws);c['logical']+=len(x['final']);c['unresolved']+=results.count(None)
            for k,j in x['initial'].items():
                assert raws[j]['seq']==plan['arms'][k]
                l=x['final'][k]
                if l!=j:
                    assert k not in ('P','W')and results[l][1]==1
                    tape=raws[j]['value']['world'];at=len(r['force'])+len(raws[j]['seq'])
                    turn=r['pub']['board']['round'];states={y['step']:y for y in tape['night']}
                    decision=next(y for y in tape['search_log']if y['step']>=at and states[y['step']]['board']['round']>turn)
                    step=decision['step'];assert states[step]['board']['round']==turn+1
                    opts=[o for o in decision['options']if o['end'].get('terminal')and o['end']['hp']>0]
                    best=max(opts,key=lambda z:z['end']['hp'])
                    assert r['force']+raws[l]['seq']==tape['tape'][:step]+best['actions']
                    assert results[l][0]==best['end']['hp'];c['rebind']+=1
            group.append([{k:results[j]for k,j in x[name].items()}for name in ('final','initial')])
        table.append([i,m,r['row']['entry_key'],group])
    c['keys']=len(keys)-initial
    assert c['keys']==len(roster)*s['conditions']
    h=record(p/'scores.gz',table)
    report=dict(source=fh(p/'done.json'),keys=c,table=h,reader=fh(Path(__file__)))
    record(p/'verified.json',report);print('verified',tag,c,round(time.monotonic()-t0,1))
if __name__=='__main__':
    (audit_plan if sys.argv[1]=='plan'else audit_full)(sys.argv[2])
