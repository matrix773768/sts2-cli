"""Cold cross-footing. No producer, simulator or combat rule imports."""
from pathlib import Path
import hashlib,gzip,sys,io,json,csv,zipfile,statistics
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent;R=H.parents[1];D=R/'docs/combat-solve-6'
sys.path.insert(0,str(H.parent/'panel-access-1'))
import access
W=R.parent;A=W/'sts2-assets/experiment-logs'
Z=A/'combat-solve-6/run01';P=A/'combat-solve-5/run01';O=A/'combat-solve-4/run01'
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
    v=read('lock.json');base=read(P/'lock.json');a=read('pre.json');f=read(D/'DOMAIN.json')
    assert v==read(D/'LOCK.json')and f['policy']==sha(Z/'lock.json')
    for p,k in [(H/'scope6.py','scope'),(Z/'release.gz','data'),(Z/'scan.gz','observations'),(Z/'breadth2.gz','branch_test')]:assert sha(p)==f[k]
    assert sha(Z/'build/b1/service.exe')==v['binary']==sha(Z/'build/r2/service.exe')
    assert sha(P/'build/b1/service.exe')==base['binary']==a['oldbinary']
    assert v['head']==a['head']=='41c621365e9949e303aff18b0a572ac101b14120'
    assert v['search']==a['config']==base['config']==[4,3,1400,12000,34000,16,36]
    for root,files in [(R/'engine/combat-math-engine',v['library']),(H,v['code']),(W,a['inputs']),(Z,v['inputs']),(A/'combat-por-2/run01/build/guarded/simulation/crates',a['source'])]:
        for k,x in files.items():assert sha(root/k)==x,k
    with zipfile.ZipFile(W/'CombatLab25/COMBAT-SOLVE-5-results.zip')as z:
        for k,x in base['library'].items():assert digest(z.read('engine/combat-math-engine/'+k))==x
        assert digest(z.read('docs/combat-solve-5/LOCK.json'))==sha(P/'lock.json')
    assert read('pilot.json')['selection']==sha(Z/'cases.gz')
    assert read('pilot.json')['at']<v['at']<f['at']
    return v
def pools():
    cat=read(A/'combat-optimal-5/run01/build/catalogB/meta.json')['rows'];tab=table('POOLS')
    groups=defaultdict(list)
    for r in tab:groups[r['source']].append(r)
    assert list(map(len,groups.values()))==[33,33,33,27,18,51]
    cards=[c[2]for c in cat if c[:2]==['red','Attack']]
    for name,rows in groups.items():
        expect=cards if name.startswith('InfernalBlade')else [c[2]for c in cat if ('Colorless'if c[0]=='white'else c[1])+'Potion'==name]
        assert [r['kind']for r in rows]==expect
        for j,r in enumerate(rows,1):
            assert j==int(r['ticket']) and int(r['den'])==math.perm(len(rows),3 if name.endswith('Potion')else 1)
            assert (r['primary']=='ready')==(expect==cards)
    src=(R/'engine/combat-math-engine/src/generation.rs').read_text('utf8')
    assert re.findall(r'\}, // (\w+)',src)==cards
    for n,f in [('test',132),('stress',168),('mix',132)]:
        s=read(n+'/r2.gz')
        assert len(s['ok'])==f and not s['errors']
        if n=='test':
            for k,t in itertools.product(['blade','potion'],[False,True]):
                assert sorted(x['name']for x in s['ok']if x['source']==k and x['delay']==t and x['played'])==sorted(cards)
    assert len(read('stress/proto.gz')['errors'])==33
    for r in read('counter.gz'):
        assert {tuple(t[1])for t in r['outcomes']}=={(),('StrikeIronclad',)}
    return cards
def census(auth):
    moves=table('MOVEMENT');index={};donors=set();before=set();fresh=set()
    counts=Counter();arms={x['rank']:x for x in read('breadth2.gz')}
    for r,x,y,z,m in zip(read(O/'scope-candidate.gz'),read(P/'quotes/b1-all.gz'),read('scan.gz'),read('release.gz'),moves,strict=True):
        access.require_dev(auth,r['entry'],r['donor'])
        k=key([r['entry'],r['donor']]);assert k==x['key']==y['key']==z['key']and k[:16]==m['id']
        assert k not in index;index[k]=r
        old=set(x['domain']['blocks']);target=bool(old)and old<={'pair.codec','generation.attack','potion.AttackPotion'}
        assert target==(y['scope']=='target')
        assert not y.get('diff')
        raw=not y['blocks'];ok=z['passed']
        assert raw==('quote'in y)==bool(y.get('menu'))==bool(int(m['raw']))
        assert (not old)==bool(int(m['s5']))
        if not old:
            before.add(r['donor'])
            assert x['domain']['menu']==y['menu']
            for n,t in x['quote'].items():assert n=='ns'or y['quote'][n]==t
        if raw:
            deny='DropletOfPrecognition'in r['pots']and (target or 'Headbutt'in r['extra'])
            assert ok!=deny and z['blocks']==(['top.extract']if deny else [])
            if target:
                p=arms.pop(r['rank'])
                assert ('error'in p)==deny
                if ok:
                    assert sorted(a[0]for a in p['arms'])==list(range(1,34))
                    assert all(a[2]and a[3]for a in p['arms'])
                    counts['successor']+=33
        else:assert not ok and z['blocks']==y['blocks']
        assert ok==(not z['blocks']) and m['blocks']=='|'.join(z['blocks'])
        for name in ['static','s6','menu','quote']:assert int(m[name])==ok
        if ok:
            donors.add(r['donor']);counts[r['room']]+=1
            if old:
                assert target
                fresh.add(r['donor']);counts['gain']+=1
        elif not old:counts['lost']+=1
    counts.update(entries=len(index),donors=len(donors),new_donors=len(fresh),first=len(fresh-before),old_donors=len(before))
    assert len(index)==8192 and not arms and counts['successor']==3234
    for v in table('SCOPE'):
        group=v['group']
        t=[m for m in moves if v['room']in ('all',m['room']) and (group in ('all',m['group'])or group=='new'and m['group']not in ('legacy','other'))]
        assert len(t)==int(v['count'])
        for n in ['s5','s6','raw','full']:assert sum(int(s[n])for s in t)==int(v[n])
    return index,counts,{m['case']:m for m in moves if m['case']}
def integral():
    count=Counter()
    for k,v in read('integration/r2.gz').items():
        nums={int(i):Fraction(x[0])for i,x in v['q'].items()}
        if v['direct']:mu=sum(nums.values())/33
        else:
            mu=sum(min(nums[0],*(nums[y]for y in x))for x in itertools.combinations(range(1,34),3))/5456
        assert mu==Fraction(v['truth'])
        rows=[r for r in table('INTEGRATION')if r['case']==k]
        for r,a,t in zip(rows,v['real'],v['approx'],strict=True):
            assert float(r['error'])==t[3] and abs(t[2]-float(mu)-t[3])<1e-10
            assert a[0]==t[0]==int(r['offset'])
            if t[0]:
                count['repeats']+=1;count['changed']+=int(a[1][0]!=v['real'][0][1][0])
    assert len(table('COST'))==len(table('MICRO'))==24
    return count
def review():
    assert __debug__
    auth=access.load_dev();assert len(auth)==8192
    lock=provenance();cards=pools();entries,cnt,moves=census(auth)
    stats=defaultdict(Counter);donors=set();quotes=table('QUOTES')
    old={entries[v['key']]['donor']for v in read(P/'panel.gz')}
    for j,(mark,b)in enumerate(zip(read('cases.gz'),table('BATTLES'),strict=True),1):
        k=f'G{j:02d}';r=entries[mark['key']];credit=int(b['credit'])
        assert k==b['case']and b['id']==moves[k]['id']==mark['key'][:16]
        assert credit==int(moves[k]['full'])==int(moves[k]['s6'])
        assert r['donor']not in donors;donors.add(r['donor'])
        if j>4:assert r['donor']not in old and not r['used']and (r['part']=='probe')==(j>20)
        path=Z/f'final/b1/{k}.gz';pair=read(path);z=pair['D'];u=pair['U'];cold=read(f'cold/b1/{k}.gz')
        assert 'failed'not in cold and cold['source']==sha(path)and cold['refs']['D']==cold['refs']['U']
        assert z['full']['fingerprint']==cold['refs']['D']['receipt']
        for name in ['states','tape','full','terminal','loss','dead']:assert u[name]==z[name]
        assert z['mode']==1 and u['mode']==0 and not any(q['fast']for q in u['quotes'])
        assert z['width']==4 and z['picks']==3
        assert [a for q in z['quotes']for a in q['path']]==[x['action']for x in z['states']]
        loss=0;plays=0;reveals=[];got=[]
        for i,(a,t,idx,paid)in enumerate(zip(cold['events'],z['states'],z['tape'],z['full']['paid'],strict=True)):
            assert a[:7]==[i,int(z['switch'][i]=='F'),t['action'],idx,t['price'],t['weight'],t['den']]
            assert 0<t['weight']<=t['den']and t['action']in t['menu']and t['paid']==paid and idx==t['idx']
            assert t['price']==sum(max(0,h-l)for h,l in paid)
            loss+=t['price'];s=list(map(int,t['state']));act=t['action']
            if j<=4:continue
            if t['label'].startswith('InfernalBlade')or (act==82 and s[29]==28)or (act==87 and s[161]==28):
                reveals.append(i+1);assert t['den']in (33,32736)
                if t['den']==33:got.append(cards[int(z['states'][i+1]['state'][139])-1])
            if act in (98,99,100):
                assert s[27]==18 and len(set(s[139:142]))==3
                got.append(cards[s[139+act-98]-1])
            if s[27]!=18 and s[139]and (act in (88,89,90,93)and s[41]or 1<=act<=64 and (act-1)//4==z['code'][1]):
                plays+=1
        assert b['got']=='|'.join(got)and len(reveals)==int(b['use'])and int(b['play'])==plays
        assert loss==int(b['loss'])==z['loss']==cold['refs']['D']['loss']
        assert int(b['steps'])==z['full']['steps']==len(z['states'])and len(cold['sides'])==int(b['sides'])
        for pos,act,idx,fee,w,d,*rest in cold['sides']:
            t=z['states'][pos];assert act in t['menu']and act!=t['action']and 0<w<=d
        cursor=0
        for q,m in zip(z['quotes'],[x for x in quotes if x['case']==k],strict=True):
            assert cursor==int(m['offset']);cursor+=len(q['path'])
            assert q['support']==q['menus']*32736+(q['generated']-q['menus'])*33
            assert 0<=q['unseen']<=q['den'] and q['expanded']<=q['support']
            for field in 'roots nodes edges hits support generated expanded menus sources truncated ns real_outside'.split():assert q[field]==int(m[field])
            if cursor in reveals:
                assert q['unseen']==q['den']-3 and q['real_outside']and cursor<len(z['states'])
        for group in ['observed']+(['credited',b['source'],b['role']]if credit else []):
            stats[group]['n']+=1
            for name in 'steps loss dead sides quotes use take skip outside play edges generated support expanded truncated'.split():stats[group][name]+=int(b[name])
    assert len(donors)==28 and stats['transfer']['n']==7
    review=dict(lock=sha(Z/'lock.json'),domain=sha(D/'DOMAIN.json'),scope=cnt,totals=stats,approx=integral(),
        files={p.name:sha(p)for p in H.glob('*.py')},csv={p.name:sha(p)for p in D.glob('*.csv')})
    path=D/'REVIEW.json'
    if sys.argv[1:]==['issue']:
        assert not (Z/'closed.json').exists()
        with path.open('x',encoding='utf8',newline='\n')as f:json.dump(review,f,indent=2,sort_keys=True)
    elif sys.argv[1:]!=['check']:assert read(path)==review
    print(cnt,stats['credited'],review['approx'])
if __name__=='__main__':review()
