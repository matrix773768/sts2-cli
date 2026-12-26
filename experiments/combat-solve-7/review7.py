"""Cold cross-footing. No producer, simulator or combat rule imports."""
from pathlib import Path
import hashlib,gzip,sys,io,json,csv,zipfile,statistics
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent;R=H.parents[1];D=R/'docs/combat-solve-7'
sys.path.insert(0,str(H.parent/'panel-access-1'))
import access
W=R.parent;A=W/'sts2-assets/experiment-logs'
Z=A/'combat-solve-7/run01';P=A/'combat-solve-6/run01';O=A/'combat-solve-4/run01'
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
import math,itertools,re
from fractions import Fraction
def provenance():
    v=read('lock.json');old=read(P/'lock.json');a=read('pre.json');scope=read(D/'DOMAIN.json')
    assert v==read(D/'LOCK.json')and scope['policy']==sha(Z/'lock.json')
    for p,k in [(H/'release7.py','scope'),(Z/'release.gz','data'),(Z/'scan/b1.gz','observations'),(Z/'breadth.gz','branch_test'),(Z/'counter.gz','counter')]:assert sha(p)==scope[k]
    assert sha(Z/'build/b1/service.exe')==v['binary']==sha(Z/'build/r2/service.exe')
    assert sha(P/'build/b1/service.exe')==old['binary']
    assert v['head']==a['head']=='e036fbc757f8481194c0bb29e37d8286ade36003'
    assert v['search']==a['config']==old['search']==[4,3,1400,12000,34000,16,36]
    assert v['q']==0 and v['wire']==179
    crates=A/'combat-por-2/run01/build/guarded/simulation/crates'
    for root,files in [(R/'engine/combat-math-engine',v['library']),(H,v['code']),(W,a['inputs']),(Z,v['inputs']),(crates,read(P/'pre.json')['source']),(crates,read('lead.gz')['source'])]:
        for name,dig in files.items():assert sha(root/name)==dig,name
    with zipfile.ZipFile(W/'CombatLab25/COMBAT-SOLVE-6-results.zip')as z:
        for k,x in old['library'].items():assert digest(z.read('engine/combat-math-engine/'+k))==x
        assert digest(z.read('docs/combat-solve-6/LOCK.json'))==sha(P/'lock.json')
    assert read('pilot.json')['selection']==sha(Z/'panel.gz')and read('pilot.json')['at']<v['at']<scope['at']
    # Resolve each registered native spec, independently of the printed CSV.
    iron=crates/'sts2-content/src/cards/ironclad'
    raw=(iron/'specs.rs').read_text('utf8').split('fn ironclad_combat_generatable_specs()')[1].split('\n}')[0]
    cards=[]
    for name in re.findall(r'super::(\w+)::spec\(\)',raw):
        spec=(iron/(name+'.rs')).read_text('utf8').split('fn spec()')[1].split('..CardSpec')[0]
        if 'CardType::Power'in spec:
            cards.append((name,re.search(r'id: CardId::(\w+)',spec)[1],int(re.search(r'cost: (\d+)',spec)[1])))
    rows=table('POOLS');defs=re.findall(r'power\((\d+), (\d+)\)',(R/'engine/combat-math-engine/src/powers.rs').read_text('utf8'))
    assert len(cards)==len(rows)==len(defs)==18
    lead=read('lead.gz');traces=read('trigger/r2.gz')
    for i,((name,k,c),r,(code,cost))in enumerate(zip(cards,rows,defs,strict=True),1):
        assert (name,k,c)==(r['source'],r['kind'],int(r['cost']))and r['code']==code and int(cost)==c
        assert int(r['ticket'])==i and int(r['wire'])==i+64 and int(r['den'])==4896
        assert lead['rows'][k]['powers']==lead['decks'][k]['powers']==[[r['power'],int(r['base'])]]
        assert lead['decks'][k+'+']['powers']==[[r['power'],int(r['plus'])]]
        assert lead['decks'][k+'+']['card']['base_cost']==int(r['upcost'])
        assert {x['src']for x in traces['ok']if x['name']==k}=={'grant','deck'}
    for name,n in [('risk',18),('test',90),('trigger',36)]:
        t=read(name+'/r2.gz');assert len(t['ok'])==n and not t['errors']
    for name in ['deck','upgrade','grant','delay','skip']:
        assert {t['name'] for t in read('test/r2.gz')['ok']if t['arm']==name and t['played']==(name!='skip')}==set(lead['rows'])
    cache=read('cache.gz')
    for i in range(0,9,3):
        group=cache[i:i+3]
        assert [v['mode']for v in group]==[0,2,3]
        assert group[0]['q']['hits']>0 and not group[2]['q']['hits']
        assert all(not v['q']['truncated'] and v['q']['path']==[5,0]and v['q']['value']=='1'and v['mass']==group[0]['mass']for v in group)
    assert len(read('isolate/r2.gz')['aligned'])==18
    assert [t[1]for t in read('isolate/r2.gz')['checks']]==[1,0,0,1]
    assert {t['name']for t in read('counter.gz')if 'error'in t}=={'taunt','rupture'}
    assert any('21 passed; 0 failed'in f.read_text()for f in (Z/'logs').glob('final-unit*'))
    return [k for n,k,c in cards]
def census(auth):
    index={};before=set();after=set();fresh=set();counts=Counter();menu_rows=0
    checks={x['rank']:x for x in read('breadth.gz')}
    scan=read('scan/b1.gz');moves=table('MOVEMENT');public={t['rank']:t for t in read('public.gz')}
    for r,x,y,z,m in zip(read(O/'scope-candidate.gz'),read(P/'release.gz'),scan,read('release.gz'),moves,strict=True):
        access.require_dev(auth,r['entry'],r['donor'])
        k=key([r['entry'],r['donor']]);assert k==x['key']==y['key']==z['key']and m['id']==k[:16]
        assert k not in index;index[k]=r
        assert x['passed']==y['old']==bool(int(m['s6']))
        ok=z['passed'];assert ok==(not z['blocks'])==bool(int(m['s7']))and m['blocks']=='|'.join(z['blocks'])
        assert not y.get('delta')
        if x['passed']:before.add(r['donor'])
        if y['pp']and not y['blocks']:
            arm=checks.pop(r['rank']);assert arm['key']==k and arm['a']in (82,87)
            group=defaultdict(set);count=Counter()
            for rank,j,t,h,path,value,edges,n in arm['witness']:
                seen=list(itertools.islice(itertools.permutations(range(65,83),3),rank,rank+1))[0]
                assert t==(0 if j==3 else seen[j])and path and edges>0
                group[t].add(h);count[t,j]+=1
                if ok:menu_rows+=1
            assert set(group)==set(range(65,83))|{0}and all(len(s)==1 for s in group.values())
            assert count[0,3]==18 and all(count[i,j]==1 for i in range(65,83)for j in range(3))
        if ok:
            assert y['quote']['edges']==z['edges']and y['quote']['path']and z['retest']>0 and not y['blocks']
            after.add(r['donor']);counts[r['room']]+=1
            if not x['passed']:
                fresh.add(r['donor']);counts['gain']+=1
                assert r['rank']in public
                deck={s.rstrip('+')for s in public[r['rank']]['deck']}
                assert not {'RuptureCard','InfernoCard'}<=deck
                if y['pp']:assert 'Taunt'not in deck
        elif not y['blocks']:counts['revised']+=1
        if not ok and x['passed']:counts['lost']+=1
    assert len(index)==8192 and not checks and counts['lost']==0
    counts.update(entries=len(index),before=len(before),after=len(after),new_donors=len(fresh),first=len(fresh-before),successors=menu_rows)
    for v in table('SCOPE'):
        t=[m for m in moves if v['room']in ('all',m['room']) and v['group']in ('all',m['group'])]
        assert len(t)==int(v['count'])
        for n in ['s6','s7','raw','full']:assert sum(int(m[n])for m in t)==int(v[n])
    return index,counts,{m['case']:m for m in moves if m['case']}
def integration():
    import random
    result={};rows=table('INTEGRATION')
    for k,v in read('q.gz').items():
        n=18 if v['d']==4896 else 33;cost={int(i):Fraction(x[0])for i,x in v['vals'].items()}
        if v['direct']:mu=sum(cost.values())/n
        else:
            mu=sum(min(cost[0],*(cost[y]for y in triple))for triple in itertools.combinations(range(1,n+1),3))/math.comb(n,3)
            perms=list(itertools.permutations(range(1,n+1),3))
        assert mu==Fraction(v['truth'])
        t=[r for r in rows if r['case']==k];assert len(t)==22
        for row in t:
            ranks=list(map(int,row['tickets'].split('|')))
            if v['direct']:est=sum(cost[i+1]for i in ranks)/3
            else:
                triples=[perms[i]for i in ranks]
                if row['arm']=='Q':
                    a=list(range(1,n+1));random.Random(int(row['seed'])).shuffle(a)
                    assert list(itertools.chain(*triples))==a[:9] and int(row['distinct'])==9
                est=sum(min(cost[0],*(cost[i]for i in group))for group in triples)/3
            assert abs(float(est-mu)-float(row['error']))<1e-12
        if v['direct']:assert len({(r['path'],r['edges'],r['value'])for r in t})==1
        result[k]={a:statistics.mean(abs(float(r['error']))for r in t if r['arm']==a)for a in ['base','Q']}
    return result
def review():
    assert __debug__
    auth=access.load_dev();assert len(auth)==8192
    cards=provenance();entries,cnt,moves=census(auth)
    donors=set();totals=defaultdict(Counter);quotes=table('QUOTES')
    old={entries[v['key']]['donor']for v in read(P/'cases.gz')+read(A/'combat-solve-5/run01/panel.gz')}
    for j,(mark,b,obs)in enumerate(zip(read('panel.gz'),table('BATTLES'),read('observed.gz'),strict=True),1):
        k=f'P{j:02d}';r=entries[mark['key']]
        assert k==b['case']==obs['case']and b['id']==moves[k]['id']==mark['key'][:16]
        assert moves[k]['full']==moves[k]['s7']=='1'and r['donor']not in donors;donors.add(r['donor'])
        if j>4:assert r['donor']not in old and not r['used']and (r['part']=='probe')==(j>27)
        path=Z/f'final/b1/{k}.gz';pair=read(path);z,u=pair['D'],pair['U'];cold=read('cold/b1/'+k+'.gz')
        assert 'failed'not in cold and cold['source']==sha(path)and cold['refs']['D']==cold['refs']['U']
        assert z['full']['fingerprint']==cold['refs']['D']['receipt']==obs['receipt']
        for name in ['states','tape','full','terminal','loss','dead']:assert u[name]==z[name]
        assert z['mode']==1 and u['mode']==0 and not any(q['fast']for q in u['quotes'])
        assert z['width']==4 and z['picks']==3
        assert [a for q in z['quotes']for a in q['path']]==[x['action']for x in z['states']]
        loss=0;reveals=[];got=[];inst=[];hits=Counter()
        for i,(a,t,idx,paid,o)in enumerate(zip(cold['events'],z['states'],z['tape'],z['full']['paid'],obs['steps'],strict=True)):
            assert a[:7]==[i,int(z['switch'][i]=='F'),t['action'],idx,t['price'],t['weight'],t['den']]
            assert 0<t['weight']<=t['den']and t['action']in t['menu']and t['paid']==paid and idx==t['idx']
            assert t['price']==sum(max(0,h-l)for h,l in paid)==o['paid']
            loss+=t['price'];s=list(map(int,t['state']));act=t['action'];assert len(s)==179 and act==o['act']
            if o['installed']:inst.append(o['installed'])
            hits.update(o['hits'])
            if j<=4:continue
            if (act==82 and s[29]==29)or(act==87 and s[161]==29):
                reveals.append(i+1);assert t['den']==4896
                y=list(map(int,z['states'][i+1]['state']))
                assert y[27]==18 and [cards[t-65]for t in y[139:142]]==o['options']
            if act in (98,99,100):
                assert s[27]==18 and len(set(s[139:142]))==3
                got.append(cards[s[139+act-98]-65])
        assert b['chosen']=='|'.join(got)and len(reveals)==int(b['use'])and b['installed']=='|'.join(inst)
        assert hits==obs['counts'] and sum(hits.values())==int(b['windows'])
        assert loss==int(b['loss'])==z['loss']==cold['refs']['D']['loss']
        assert int(b['steps'])==z['full']['steps']==len(z['states'])and len(cold['sides'])==int(b['sides'])
        for pos,act,idx,fee,w,d,*rest in cold['sides']:
            t=z['states'][pos];assert act in t['menu']and act!=t['action']and 0<w<=d
        cursor=0
        for q,m in zip(z['quotes'],[x for x in quotes if x['case']==k],strict=True):
            assert cursor==int(m['offset']);cursor+=len(q['path'])
            assert q['support']==q['menus']*(4896 if b['source']=='E+'else 32736)+(q['generated']-q['menus'])*33
            assert 0<=q['unseen']<=q['den'] and q['expanded']<=q['support']
            for field in 'roots nodes edges hits support generated expanded menus sources truncated ns real_outside'.split():assert q[field]==int(m[field])
            if cursor in reveals:assert q['unseen']==q['den']-3 and q['real_outside']and cursor<len(z['states'])
        for group in {'all',b['source'],b['role']}:
            totals[group]['n']+=1
            for field in 'steps loss dead sides quotes use skip outside target_install target_windows edges generated support expanded truncated'.split():totals[group][field]+=int(b[field])
    assert len(donors)==33 and totals['transfer']['n']==6
    assert len(table('COST'))==66 and len(table('MICRO'))==24
    receipt=dict(lock=sha(Z/'lock.json'),domain=sha(D/'DOMAIN.json'),scope=cnt,totals=totals,approx=integration(),
        files={p.name:sha(p)for p in H.glob('*.py')},csv={p.name:sha(p)for p in D.glob('*.csv')})
    path=D/'REVIEW.json'
    if sys.argv[1:]==['issue']:
        assert not (Z/'closed.json').exists()
        with path.open('x',encoding='utf8',newline='\n')as f:json.dump(receipt,f,indent=2,sort_keys=True)
    elif sys.argv[1:]!=['check']:assert read(path)==receipt
    print(cnt,totals['all'],receipt['approx'])
if __name__=='__main__':review()
