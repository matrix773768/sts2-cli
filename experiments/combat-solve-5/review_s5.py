"""Cold cross-footing. No producer, simulator or combat rule imports."""
from pathlib import Path
import hashlib,gzip,sys,io,json,csv,zipfile,statistics
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent;R=H.parents[1];D=R/'docs/combat-solve-5'
sys.path.insert(0,str(H.parent/'panel-access-1'))
import access
W=R.parent;A=W/'sts2-assets/experiment-logs'
Z=A/'combat-solve-5/run01';P=A/'combat-solve-4/run01'
def digest(v):return hashlib.sha256(v).hexdigest()
def key(v):return digest(json.dumps(v,separators=(',',':'),sort_keys=True).encode())
def sha(p):return digest(p.read_bytes())
def read(p):
    p=Z/p
    with (gzip.open(p,'rb')if p.suffix=='.gz'else p.open('rb'))as f:
        t=f.read(64<<20);assert not f.read(1)
        return json.loads(t)
def table(n):
    with (D/(n+'.csv')).open(encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def cleaned(q):return {k:v for k,v in q.items()if k not in ('ns','real_outside')}
def review():
    auth=access.load_dev();assert len(auth)==8192
    b0=read('lock-b0.json');b1=read('lock.json')
    assert b1==read(D/'LOCK.json')and b0==read(D/'B0.json')and b1['b0']==sha(Z/'lock-b0.json')
    orig=read(P/'lock.json')
    assert orig['library']==b0['library']and orig['driver']==b0['driver']==b1['driver']
    assert orig['search']==b1['config']==b0['search']==[4,3,1400,12000,34000,16,36]
    assert sha(P/'build/candidate/service.exe')==b0['binary']==orig['binary']
    assert sha(Z/'build/b1/service.exe')==b1['binary']==sha(Z/'build/try1/service.exe')
    assert sha(P/'scope-candidate.gz')==orig['inputs']['scope-candidate.gz']
    with zipfile.ZipFile(W/'CombatLab25/COMBAT-SOLVE-4-results.zip')as z:
        for k,h in b0['library'].items():assert digest(z.read('engine/combat-math-engine/'+k))==h
    for root,items in [(Z,b0['assets']),(Z,b1['assets']),(H,b0['sources']),(H,b1['code']),(R/'engine/combat-math-engine',b1['library']),(H.parent/'combat-solve-4',b1['driver'])]:
        for k,h in items.items():assert sha(root/k)==h,k
    marks=read('panel.gz')
    rev={v['key']:'S%02d'%j for j,v in enumerate(marks,1)}
    assert len(rev)==39 and b0['at']<b1['at']
    checks=read('controls-try1.gz')
    assert len(checks['items'])==70 and all(v['d']>=v['w']>0 for v in checks['items'])
    for t in checks['synthetic'][:2]:
        for a,i,(d,weights),n,m,h in t['values']:assert sum(weights)==d==4 and weights==[1,1,2] and n<=m
    assert all(t['reason']for t in checks['synthetic'][2:])
    a=read('witness-b0.gz');b=read('witness-try1.gz')
    assert sum('failure'in t for t in a)==3
    for v,w in zip(a,b,strict=True):
        assert v['case']==w['case']and 'failure'not in w
        for x,y in zip(v['steps'],w['steps'],strict=True):
            assert all(x[k]==y[k]for k in ['public','next','label','idx','paid'])
            assert y['match'][0]==sum(max(0,h-l)for h,l in y['paid'])
    old=read(P/'scope-candidate.gz')
    entries={};qs={};stats=Counter();tallies=defaultdict(Counter)
    held={r['donor']for r in old if r['rank']in {d['rank']for d in marks if d['role']=='transfer'}}
    assert len(held)==8
    for part in ('primary','reserved'):
        for t in read('quotes/b0-'+part+'.gz'):
            assert t['key']not in qs;qs[t['key']]=(part,t)
    assert len(qs)==8192
    changed=Counter();families=defaultdict(set);new=defaultdict(set)
    for r,x,y,m,c in zip(old,read('b0.gz'),read('quotes/b1-all.gz'),table('MOVEMENT'),table('GATES'),strict=True):
        access.require_dev(auth,r['entry'],r['donor'])
        k=key([r['entry'],r['donor']])
        assert k==x['key']==y['key'] and k[:16]==m['id']==c['id']and m['room']==r['room']
        assert r['rank']==x['rank']==y['rank']and r['gaps']==x['gaps'] and c['old_gaps']=='|'.join(x['gaps'])
        assert k not in entries;entries[k]=r
        part,w=qs[k]
        assert (part=='reserved')==(r['donor']in held)
        assert int(m['r4'])==int(r['stage']!='deny')
        assert c['r4_first']==r['why'] and c['r4_stage']==r['stage']
        assert c['b0_blocks']=='|'.join(x['blocks'])and m['blocks']=='|'.join(y['domain']['blocks'])
        for name,t,v in [('b0',w,x),('b1',y,y['domain'])]:
            ok=not v['blocks'];assert ok==v['static']==bool(int(m[name]))==('quote'in t)==bool(v.get('menu'))
            assert (c['b0_quote']if name=='b0'else m['quote'])==('1'if ok else '')
            if ok:
                q=t['quote'];assert q['path']and q['den']>=q['unseen']>=0 and 'failure'not in t
                for n in ('edges','fast','truncated','open','ns','unseen'):
                    tallies[name][n]+=q[n]if n!='unseen'else int(q[n]!=0)
                tallies[name]['hit']+=int(q['truncated']>0)
            stats[name]+=int(ok)
        if not x['blocks']:
            assert x['menu']==y['domain']['menu']
            assert cleaned(w['quote'])==cleaned(y['quote'])
        if m['b0']!=m['b1']:changed['|'.join(x['blocks'])]+=1
        assert m['full']==('1'if k in rev else '') and c['case']==rev.get(k,'')
        stats['prior']+=int(r['why']=='prior')
        if m['r4']=='0'and m['b0']=='1':stats['prior_gain']+=int(r['why']=='prior')
        if m['r4']=='1':stats['r4']+=1
        if not y['domain']['blocks']:new['b1'].add(r['donor'])
        for name,sets in [('potions',{'potion.'+kind+'Potion'for kind in ('Power','Skill','Attack','Colorless')}),('infernal',{'generation.attack'}),('wuppy',{'card.Injury','relic.Wuppy','zone-modifier'})]:
            if y['domain']['blocks']and set(y['domain']['blocks'])<=sets:
                families[name].add(k);new[name].add(r['donor'])
    assert len(entries)==8192 and stats['r4']==2039 and stats['prior']==5971
    assert len(set(k[:16]for k in entries))==8192
    assert len({entries[v['key']]['donor']for v in marks})==39
    bundles={k:[len(v),len(new[k]),len(new[k]-new['b1']),Counter(entries[t]['room']for t in v)]for k,v in families.items()}
    result=Counter();roles=defaultdict(Counter);events=[0]*10
    cases=table('BATTLES')
    for pos,(m,summary)in enumerate(zip(marks,cases,strict=True)):
        r=entries[m['key']];case=rev[m['key']]
        assert case==summary['case'] and summary['id']==m['key'][:16]and r['rank']==m['rank']
        if m['role']=='transfer':assert r['donor']in held and r['part']=='probe'
        else:assert r['donor']not in held
        path=Z/f'final/b1/{case}.gz'
        pair=read(path);z=pair['D'];u=pair['U'];t=read(f'cold/b1/{case}.gz')
        assert t['source']==sha(path) and t['refs']['D']==t['refs']['U'] and 'failed'not in t
        ref=t['refs']['D']
        assert z['tape']==u['tape']and z['full']==u['full']and z['states']==u['states']
        assert z['width']==4 and z['picks']==3 and z['mode']==1 and u['mode']==0
        assert z['full']['fingerprint']==ref['receipt']and sha(Z/f'cold/b1/{case}.gz')==summary['cold']
        assert [a for q in z['quotes']for a in q['path']]==[v['action']for v in z['states']]
        assert sum(len(q['path'])for q in z['quotes'])==len(t['events'])==z['full']['steps']
        assert z['full']['dead']==z['dead']==int(not z['full']['settled'])
        loss=0
        for i,(a,v,idx,paid)in enumerate(zip(t['events'],z['states'],z['tape'],z['full']['paid'],strict=True)):
            assert a[:7]==[i,int(z['switch'][i]=='F'),v['action'],idx,v['price'],v['weight'],v['den']]
            assert v['action']in v['menu'] and v['paid']==paid and v['idx']==idx and 0<v['weight']<=v['den']
            assert v['price']==sum(max(0,h-l)for h,l in paid)
            loss+=v['price']
        assert loss==z['loss']==int(summary['loss'])==ref['loss']
        assert not any(q['fast']for q in u['quotes'])
        if pos<19:
            stage='pilot'if m['role']=='pilot'or case=='S01'else 'b0'
            prior=read(f'{stage}/b0/{case}.gz')['D']
            assert prior['full']==z['full']and prior['tape']==z['tape']
            assert read(f'cold/b0/{case}.gz')['refs']==t['refs']
        if pos<6:
            old_z=read(P/f"run/{r['rank']}.gz")['D']
            assert z['full']==old_z['full']and z['states']==old_z['states']
        for v in z['events']:events=[i+j for i,j in zip(events,v,strict=True)]
        for name in 'actions quotes sides loss dead choices post rolls drink discard fight_me second_drink edges fast truncated unseen outside open'.split():
            result[name]+=int(summary[name]);roles[m['role']][name]+=int(summary[name])
        roles[m['role']]['n']+=1
        roles[m['role']]['fight_cases']+=int(int(summary['fight_me'])>0)
    assert len(cases)==39
    for k in ('static','quote','full'):
        for v in ('r4','b0','b1'):
            group=[q for q in table('COST') if q['work']==k and q['version']==v]
            assert len(group)==3
            tallies[k][v]=[round(statistics.median(float(y[x])for y in group),3)for x in ('cpu','wall','worker','physical')]
    report=dict(lock=sha(Z/'lock.json'),stats=stats,changed=changed,bundles=bundles,results=result,roles=roles,meters=events,timing=tallies,
        csv={p.name:sha(p)for p in D.glob('*.csv')},files={p.name:sha(p)for p in H.glob('*.py')})
    f=D/'REVIEW.json'
    if sys.argv[1:]==['issue']:
        assert not (Z/'closed.json').exists()
        with f.open('x',encoding='utf8',newline='\n')as fp:json.dump(report,fp,sort_keys=True,indent=2)
    else:assert read(f)==report
    print({k:v for k,v in report.items()if k not in ('files','csv')})
if __name__=='__main__':review()
