"""Read only the two matched FULL tapes up to the first unequal executed segment.
A missing committed path is counted only against an actual deterministic option on its own side.
A later suffix can be different because both policies continue to control the fight."""
from nbase import *
from ncp import csvtext
from fixedexact import select
from concurrent.futures import ProcessPoolExecutor
from itertools import zip_longest
PAIRS=(('P','W'),('N256m29','N256m36b96'),('W','N2048m29'))
def extract(z):
    w=z['world'];f,=w['settled'];y=z['proof']['settlement'];assert z['verified']and z['verification']=='FULL'
    assert f['win']==y['win']and f['hp']==y['hp']and f['potions']==y['potions']
    paths=w['tape'];assert [u[1]for u in f['actions']]==paths and [u[2]for u in f['actions']]==y['actions']
    start=0;ledger=[]
    notes=w['search_log'];assert notes and notes[0]['step']==0
    for j,n in enumerate(notes):
        assert n['step']==start
        stop=notes[j+1]['step']if j+1<len(notes)else len(paths)
        assert stop>start
        step=tuple(paths[start:stop])
        idx=n.get('chance_override',n.get('chosen'))
        table={}
        for l,v in enumerate(n['options']):
            end=v['end'];kind='C'if not end.get('terminal')else ('victory'if end['hp']>0 else'death')
            a=tuple(v['actions'])
            assert a and a not in table
            table[a]=(kind,end['hp'],n['scores'][l]if 'scores'in n else None)
        if idx is not None:
            assert tuple(n['options'][idx]['actions'])==step,(n['step'],idx,step)
        else:assert len(step)==1
        ledger.append((start,n['turn'],step,idx is not None,table,n['stats']['steps'],sig(n.get('legal'))))
        start=stop
    assert start==len(paths)
    return ledger,paths,y['actions']
def contrast(m,i,x,y,a,b):
    left,l1,l2=x;right,r1,r2=y
    for u,v in zip_longest(left,right):
        assert u and v
        step,t,l,lc,lu,ln,lg=u;pos,t0,r,rc,ru,rn,rg=v
        assert (step,t,lg)==(pos,t0,rg)
        if l==r:continue
        assert l1[:step]==r1[:step] and l2[:step]==r2[:step]
        def status(sel,has,deck,other):
            if has:
                kind,hp,score=deck[sel]
                if sel in other:
                    assert other[sel][:2]==(kind,hp)
                return kind,'both'if sel in other else'own',hp,score
            return 'one','direct',None,None
        lk,lplace,lh,lscore=status(l,lc,lu,ru)
        rk,rplace,rh,rscore=status(r,rc,ru,lu)
        event=next(j for j in range(step,min(len(l1),len(r1)))if l1[j]!=r1[j])
        assert l2[:event]==r2[:event]
        return dict(master=m,rank=i,base=a,test=b,tag=lplace+'-'+rplace,
            segment=step,acted=event,same_lead=int(l[0]==r[0]),turn=t,base_kind=lk,test_kind=rk,
            base_end=lh,test_end=rh,base_score=lscore,test_score=rscore,base_steps=ln,test_steps=rn,
            base_candidate_count=len(lu),test_candidate_count=len(ru),path_base=list(l),path_test=list(r),
            act_base=str(l2[event]),act_test=str(r2[event]))
    raise AssertionError('different tapes never diverged')
def work(job):
    master,settings,pairs=job
    have={}
    for study,wanted in settings.items():
        file=T/'fixed'/study/'receipts'/master[:2]/(master+'.gz');digest=fh(file)
        for x,z in select(file,wanted):
            rank,arm,proof,tape=wanted[x['key']]
            assert digest==proof and x['rank']==rank and arm==x['arm']
            assert sig(z['world']['tape'])==x['tape']==tape
            have[rank,arm]=extract(z)
            del z
    assert len(have)==sum(len(z)for z in settings.values())
    return [contrast(master,i,have[i,a],have[i,b],a,b)for i,a,b in pairs]
def run(n='5'):
    guard(2e9)
    f=T/'fixed/f5'
    verify=read(f/'verified.json');assert fh(f/'matrix.gz')==verify['results'] and not verify['unresolved']
    assert read(f/'paired/independent.json')['inputs']==fh(f/'paired/main.json')
    inputs=defaultdict(dict)
    for v in read(f/'matrix.gz'):
        assert v['arm']not in inputs[v['rank']]
        inputs[v['rank']][v['arm']]=v
    assert len(inputs)==8192
    match=defaultdict(list);config=defaultdict(lambda:defaultdict(dict));holding={};records=[];checks=Counter()
    for i,row in sorted(inputs.items()):
        for a,b in PAIRS:
            x=row[a];y=row[b];m=x['master']
            assert all(x[z]==y[z]for z in ('entry','seed','j','entry_hp','source_steps','master'))
            assert x['full']and y['full']
            hyp=dict(master=m,rank=i,base=a,test=b,cell=x['cell'],enc=x['enc'],hp=y['end']-x['end'],
                     win=y['win']-x['win'],pot=x['drink']-y['drink'],origin=x['origin'],base_orig=x['origin_run'],test_orig=y['origin_run'])
            checks[a+'/'+b]+=hyp['hp']
            if x['tape']==y['tape']:
                assert not any(hyp[k]for k in ('hp','win','pot'))and x['trace']==y['trace']
                continue
            holding[i,a,b]=hyp
            match[m].append((i,a,b))
            for z in (x,y):config[m][z['origin_run']][z['key']]=(i,z['arm'],z['file'],z['tape'])
    jobs=[(k,dict(config[k]),v)for k,v in sorted(match.items())]
    with ProcessPoolExecutor(int(n))as pool:
        for idx,result in enumerate(pool.map(work,jobs,chunksize=1)):
            if idx%192==0:print(idx,len(jobs),len(records),len(holding),now(),flush=True);guard(800e6)
            for v in result:
                r=holding.pop((v['rank'],v['base'],v['test']))
                assert r['master']==v['master']
                records.append(dict(r,**v))
    assert not holding
    groups=defaultdict(list);totals=Counter()
    for v in sorted(records,key=lambda x:(x['rank'],x['base'],x['test'])):
        a,b=v['base'],v['test'];totals[a+'/'+b]+=v['hp']
        for kind in ['all','class/'+v['tag'],'lead/'+str(v['same_lead']),'room/'+v['cell'],
                   'test/'+v['test_kind'],'base/'+v['base_kind'],'timing/'+('same'if v['acted']==v['segment']else'later')]:
            groups[a,b,kind].append(v)
    assert totals==checks
    tab=[]
    for (a,b,part),collection in sorted(groups.items()):
        def total(k):return sum(x[k]for x in collection)
        row=dict(base=a,test=b,group=part,different=len(collection),worlds=len({x['master']for x in collection}),
                 same_lead=total('same_lead'),net_hp=total('hp'),per_panel_entry=total('hp')/len(inputs),
                 better=sum(x['hp']>0 for x in collection),worse=sum(x['hp']<0 for x in collection),
                 rescued=sum(x['win']>0 for x in collection),lost=sum(x['win']<0 for x in collection),save=total('pot'))
        tab.append(row)
        if part=='all'or part.startswith('class/'):print(a,b,part,row['different'],row['net_hp'],row['rescued'],row['lost'])
    heavy=put(f/'switches.gz',records);sample=put(D/'FIRST-DIVERGENCE.csv',csvtext(tab))
    excerpt=[]
    for a,b in PAIRS:
        scoped=[v for v in records if (v['base'],v['test'])==(a,b)]
        for sign in [-1,1]:
            excerpt+=[v for v in sorted(scoped,key=lambda v:(sign*v['hp'],v['rank']))[:10]]
    paths=put(D/'FIRST-CASES.csv',csvtext(excerpt))
    print(put(D/'FIRST-DIVERGENCE.json',dict(summary=sample,cases=paths,details=heavy,script=fh(Path(__file__)),
        matrix=verify['results'],entries=len(inputs),changed=len(records),read_donors=len(jobs),
        definition='Raw tape differs. First different executed commitment, before later control by each arm. own means chosen full path absent from other menu; both means present. direct marks a single action with no chosen end. Same physical prefix, no causal attribution.')))
if __name__=='__main__':run(*sys.argv[1:])
