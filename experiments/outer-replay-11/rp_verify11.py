"""Rebuild locks and reproduce the reported numbers. Read only. No simulator calls."""
from rp_report11 import *
from rp_tests11 import exercises
from rp_locks11 import roster,tasks,keylist,isolate,cpu,PILOT
from risk9 import public8
from rp_plan11 import allocation,RULES
from rp_fit11 import predict,fit
from rules11 import fixed
import json
from metrics7 import fmt
import rp11_reference as ref
import hashlib
def equal_csv(name,rows):
    path=R/(name+'.csv')
    if not rows:
        assert not path.exists()
        return
    f=io.StringIO()
    w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
    w.writeheader()
    for t in rows:w.writerow({k:fmt(v) for k,v in t.items()})
    assert f.getvalue().encode()==path.read_bytes(),name
def matches(tables):
    for k,v in tables.items():equal_csv(k,v)
def check_menu(panel):
    for u in panel['db'].values():
        assert len(u['tape'])==u['menus'][-1]['step'] and u['menus'][0]['step']==u['step']
        assert u['region']==region(u['start'])
        assert len(set(m['floor'] for m in u['menus']))==len(u['menus'])
        assert u['start']['act']==u['act'] and u['start']['ascension']==10
        for m in u['menus']:
            assert m['act']==u['act'] and len(m['options'])==4
            assert all(o['adjacent'] for o in m['options'])
            assert m['options'][3]['stored'] is None and m['skip']==3
            for i in range(3):
                o=m['options'][i];d=o['display']
                assert m['offers'][i]==[d['kind'],bool(d['level'])]
                assert m['ench'][i]==d['enchantments'] and o['stored']['kind']==d['kind']
        # Prove no action order or future menu enters the view; do not modify evidence.
        moves=[0]*len(u['menus'])
        state=endpoint(u,moves)
        altered=dict(state,seed=0,history=None,deck=state['deck'][::-1],instances=[0]*len(state['deck']),
            future=['hidden'],after={'hp':-1},result='INVALID')
        for h in ('N','H'):assert public8(state,h)==public8(altered,h)


def setup_checks():
    config=frozen('config.json')
    assert config['head']==HEAD and config['rules']==RULES
    assert config['frozen']==sha(CONTRACT)=='97a25ff77c6f78d3ead08064fa25302ea50883839f4552a7ffb2b78e5bb52256'
    for f,h in config['scripts'].items():assert sha(HERE/f)==h
    assert sha(TEN/'results/manifest.json')==frozen('fits.json.gz')['source']
    for f in ('lock.json.gz','weights-91061.npz','weights-92317.npz','weights-93871.npz'):
        assert sha(PR/f)==fast(PR/'manifest.json')[f]
    data={r:setup(r) for r in PHASES}
    d=frozen('fits.json.gz')
    assert config['order']['held']==[t['seed'] for t in data['held']['roots']['subjects']]
    old=fast(PR/'lock.json.gz')
    seen={'key':set(),'actor':set()}
    for role,src in data.items():
        check_menu(src['roots'])
        p=src['roots'];f=src['lock']
        assert f['settings']==(PILOT if role=='pilot' else config['rules'])
        v=roster(p['db'],p['subjects'])
        restored,_=cpu(p['db'],v,old)
        if role=='held':
            restored['methods']=fixed(restored)
            restored['extra']=predict(p,restored,d)
        assert restored==f['prediction']
        jobs=tasks(v,f['settings'])
        assert jobs==f['tasks']
        ks=keylist(p['db'],jobs)
        assert sorted(ks,key=lambda t:t['key'])==sorted(f['keys'],key=lambda t:t['key'])
        for typ in seen:
            s={str(z[typ]) for z in ks}
            assert len(s)==len(ks) and not s&seen[typ]
            seen[typ].update(s)
        print('cold',role,'questions',len(v),'score tables',len(restored['results']),
            'keys',len(ks),'trained',len(restored.get('extra',{}).get('results',[])),flush=True)
    tables=describe(data)
    tables['assignments']=data['held']['lock']['prediction']['allocation']
    matches(tables)
    assert exercises()==frozen('checks.json')
    return data

def independent(data,worlds,d):
    # Build dense tables from raw per-key terminal HP, not the label/decision reader.
    mat={}
    for f,g in enumerate('AB'):
        doc=observe(g)
        for block in doc['blocks']:
            i,e,h=block['key']
            if h!=3 or not block['audit']['ok']:continue
            u=data['held']['roots']['db'][i]
            assert (i,e,f) not in mat
            x=np.full((8,64,2),np.nan)
            for c in block['shards']:
                for r in c['rows']:
                    a,b,j=c['task']['moves'][r['a']]
                    idx=16*a+4*b+j
                    assert np.isnan(x[r['k'],idx,0])
                    x[r['k'],idx]=u['start']['max']-r['end'],int(r['end']==0)
            assert np.isfinite(x).all()
            mat[i,e,f]=x
    raw=[];hist=[];names=[]
    for w in data['held']['roots']['subjects']:
        if w['status']!='accepted':continue
        i=f"{w['seed']}-{w['act']}-d3"
        enemies=sorted({e for ii,e,f in mat if ii==i},key=lambda e:e.endswith('_BOSS'))
        if len(enemies)!=2 or not all((i,e,f) in mat for e in enemies for f in [0,1]):continue
        assert enemies[0].endswith('_ELITE') and enemies[1].endswith('_BOSS')
        names.append(w['seed'])
        hist.append(int(''.join(str(r['history']) for r in data['held']['roots']['db'][i]['menus']),4))
        raw.append([[mat[i,e,k] for k in (0,1)] for e in enemies])
    ids=np.argsort(names)
    full=np.asarray(raw)[ids]
    with np.load(R/'panel.npz',allow_pickle=False) as arr:
        assert set(arr.files)=={'loss','dead','history','world'}
        assert arr['world'].dtype.kind=='U' and arr['loss'].dtype.kind in 'iu' and arr['dead'].dtype.kind in 'iu'
        assert np.array_equal(full[...,0],arr['loss']) and np.array_equal(full[...,1],arr['dead'])
        assert np.array_equal(np.asarray(hist)[ids],arr['history']) and list(map(str,sorted(names)))==arr['world'].tolist()
        independent_result=ref.panel(arr)
    assert json.loads(json.dumps(independent_result))==frozen('check.json')
    print('reference agreement',validate(d,independent_result,worlds),'tables',len(names),'worlds',flush=True)
    # Compare the within-act partial regression to a separate dummy-variable fit.
    for row in d['slopes']:
        q=[t for t in d['scatter'] if t['tier']==row['tier'] and t['filter']==row['filter']]
        x=[[float(t['act']==k) for t in q] for k in sorted({v['act'] for v in q})]
        if row['control']:x.append([t['floor'] for t in q])
        x=np.array(x+[[t['n']/5 for t in q]]).T
        y=[t[row['response']] for t in q]
        coef,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
        if rank<x.shape[1]:assert row['slope'] is None
        else:np.testing.assert_allclose(coef[-1],row['slope'],atol=1.e-8,rtol=1.e-8)
    for a in d['reversals']:
        for f in range(2 if a['checked'] else 1):
            z=mat[a['id'],a['enemy'],f][:,:,0].mean(0)
            def lookup(u,v):
                mask=(ref.paths[:,a['i']]==u)&(ref.paths[:,a['j']]==v)
                assert sum(mask)==4
                return z[mask].mean()
            prefix='B_' if f else ''
            for k,j in [('alone',3),('together',a['b'])]:
                assert a[prefix+k]==lookup(3,j)-lookup(a['a'],j)
def local(data,phases):
    sealed()
    assert dict(read(PLAN),when=None)==dict(allocation(),when=None)
    assert fast(JOB/'fit11.json.gz')==frozen('fits.json.gz')
    for role,v in data.items():
        p=v['roots'];f=v['lock']
        assert p==fast(paper(role))==pack(role,[r['seed'] for r in p['subjects']])
        assert f==fast(open_pin(v['decision'])) and f['inputs']==pin(paper(role))
        assert f['isolation']==isolate(f['keys'])
        for r in p['subjects']:
            if 'ref' not in r:continue
            q=fast(open_pin(r['ref']))
            assert q['verified'] and q['seed']==r['seed'] and q['identity']==FIX
            if r['status']!='accepted':continue
            w=q['world'];u=p['db'][f"{r['seed']}-{r['act']}-d3"]
            roots,pref,sel=decide_window(w,r['seed'],r['position'])
            assert roots==r['root'] and pref==r['preferred'] and [m['step'] for m in sel[1]]==r['chosen']
            assert u['start']==next(t['ov_pre'] for t in w['rows'] if t['step']==u['step'])
            assert u['tape']==w['tape'][:u['menus'][-1]['step']]
            for m in u['menus']:assert w['tape'][m['step']]==m['history']
    for g in phases:
        assert materialize(g)==observe(g)
        print('local complete',g,flush=True)

def verify():
    gc.disable()
    if (R/'manifest.json').exists():
        for k,v in frozen('manifest.json').items():assert sha(R/k)==v
    if '--deep' in sys.argv:
        from rp_seal11 import fileid,ThreadPoolExecutor
        seal=read(JOB/'closed.json')
        assert seal['inventory']==sha(JOB/'inventory.json.gz') and seal['manifest']==sha(R/'manifest.json')
        for name,h in seal['code'].items():assert sha(HERE/name)==h
        files=fast(JOB/'inventory.json.gz')
        def ok(t):
            path,(size,h)=t
            p=JOB/path
            return p.stat().st_size==size and fileid(p)==h
        with ThreadPoolExecutor(6) as pool:assert all(pool.map(ok,files.items()))
        print('deep hashes',len(files),'matched',flush=True)
        return
    data=setup_checks()
    if '--refit' in sys.argv:
        assert fit()==frozen('fits.json.gz')
        print('training reproduced exactly',flush=True)
    if '--setup' in sys.argv:
        if '--local' in sys.argv:local(data,['PN'])
        return
    for g in 'AB':
        assert one_fold(g)==decision(g)
    worlds,d,errors,meta=report()
    matches(d)
    assert errors==frozen('unresolved.json') and meta==frozen('coverage.json')
    independent(data,worlds,d)
    equal_csv('opening',opening_summary(data['held'],worlds))
    if '--local' in sys.argv:local(data,OWNER)
    print('all cold locks, reference, labels, reports, regressions and cases verified',flush=True)
if __name__=='__main__':verify()
