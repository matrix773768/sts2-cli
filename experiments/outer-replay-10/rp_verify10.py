"""Read-only replay of all decisions, receipt bindings and two independent estimates.
Default operates on compact files plus RP8/9. --local also checks the local source
tapes and original full payload hashes. --deep is an inventory walk after closure.
"""
from rp_report10 import *
from metrics7 import fmt
from rp_locks10 import cpu,membership,design,keylist,check_prefix
from rp_plan10 import allocation,RULES
from rp_five10 import FIVE_CONFIG
from rp_tests10 import test_tables
from risk9 import public8
from rp10_reference import evaluate_root
from pathlib import Path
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

def check_choices():
    config=frozen('config.json')
    assert config['head']==HEAD and config['rules']==RULES
    assert config['frozen']=='aaed46d45032b42e5a060820eedb3647698856951c737bb1f3646d7b2432a9eb'
    for f,digest in config['scripts'].items():assert sha(HERE/f)==digest
    assert config['order']['held']==[x['seed'] for x in setup('held')['roots']['subjects']]
    for f,p in [(EIGHT/'results','corpus.json.gz'),(PR,'lock.json.gz'),(PR,'groups.json.gz')]:
        assert sha(f/p)==fast(f/'manifest.json')[p]
    assert frozen('scales.json')==scales()
    data={k:setup(k) for k in PHASES}
    seen={'key':set(),'actor':set()}
    old=fast(PR/'lock.json.gz')
    for role,obj in data.items():
        panel=obj['roots'];lock=obj['lock'];settings=lock['settings']
        check_menu(panel)
        if role=='held':assert settings==config['rules']
        if role=='five':assert settings==FIVE_CONFIG
        items=membership(panel,role,settings)
        restored,_=cpu(panel['db'],items,old)
        assert restored==lock['prediction']
        tasks=design(panel['db'],restored,settings)
        if role=='five':tasks={g:[t for t in ts if t['depth']==5] for g,ts in tasks.items()}
        assert tasks==lock['tasks']
        got=keylist(panel['db'],tasks)
        assert sorted(got,key=lambda r:r['key'])==sorted(lock['keys'],key=lambda r:r['key'])
        for f in seen:
            s={t[f] for t in got}
            assert len(s)==len(got) and not s&seen[f]
            seen[f].update(s)
        # Replace the actual still-hidden menus by another root's data. All earlier
        # states and the corresponding token input remain exactly unchanged.
        trees=[u for u in panel['db'].values() if len(u['menus'])==3]
        for i,u in enumerate(trees):
            alt=trees[(i+1)%len(trees)]
            for depth in (1,2):
                fake=dict(u,menus=u['menus'][:depth]+alt['menus'][depth:][::-1])
                for m in seq(depth):
                    s=endpoint(prefix(u,depth),m)
                    assert s==endpoint(prefix(fake,depth),m)
                for v in restored['results']:
                    if v['id']!=u['id']:continue
                    known={m:p for m,p in zip(TREE,v['values']) if len(m)==depth}
                    expected=min(known,key=known.get)
                    assert list(expected)==v['picks']['3']['D'+str(depth)]['trace'][0]['best']
        print('cold choices',role,len(items),len(restored['results']),len(got),flush=True)
    matches(describe(data))
    assert test_tables()==frozen('checks.json')
    return data

def raw_main(data,g1,g2):
    # Re-extract labels using terminal HP. Independently compute world means,
    # alternate-fold picks, and percentile bootstrap without the reporting routines.
    byfold=[]
    for d in [g1,g2]:
        fold={}
        for block in d['blocks']:
            name,e,h=block['key']
            if h!=3 or not block['audit']['ok']:continue
            z={}
            for c in block['shards']:
                t=c['task']
                for j,s in enumerate(t['moves']):
                    hp=[r['end'] for r in c['rows'] if r['a']==j]
                    assert len(hp)==8
                    z[tuple(s)]=data['roots']['db'][name]['start']['max']-fmean(hp)
            fold[name,e]=z
        byfold.append(fold)
    raw=defaultdict(lambda:defaultdict(list))
    for model in data['lock']['prediction']['results']:
        k=model['id'],model['enemy']
        if not all(k in v for v in byfold):continue
        u=data['roots']['db'][k[0]]
        f=evaluate_root(dict(zip(TREE,model['values'][:84])),byfold[0][k],byfold[1][k],tuple(terms(u)))
        if model['arm']=='M999-N':
            for key in ('model_gain','vs_history','measured_gain','measured_vs_model'):
                raw[key][u['seed']].append(f[key])
    with (R/'paired.csv').open(encoding='utf8') as f:rows=list(csv.DictReader(f))
    for key,method,control in [('model_gain','D3','D1'),('vs_history','D3','history'),
                               ('measured_gain','X','G'),('measured_vs_model','X','D3')]:
        w=raw[key]
        assert all(len(x) in (3,6) for x in w.values())
        x=np.array([fmean(w[i]) for i in sorted(w)])
        interval=np.percentile(np.random.default_rng(71027).choice(x,size=(10000,len(x))).mean(axis=1),[2.5,97.5])
        arm='measured' if key=='measured_gain' else 'M999-N'
        row,=[q for q in rows if q['arm']==arm and q['method']==method and q['control']==control and
              q['test']=='both' and q['scope']=='all' and q['run']=='mean']
        np.testing.assert_allclose([x.mean(),*interval],[float(row[t]) for t in ('delta','lo','hi')],rtol=0,atol=1e-8)
        print('independent',key,len(x),x.mean(),interval,flush=True)

def local(data,names):
    sealed()
    assert dict(read(PLAN),when=None)==dict(allocation(),when=None)
    from rp_locks10 import isolated
    for role,doc in data.items():
        f=doc['lock'];p=doc['roots']
        assert p==fast(paper(role)) and f==fast(open_pin(doc['decision']))
        assert p==pack(role,[r['seed'] for r in p['subjects']])
        assert isolated(f['keys'])==f['isolation']
        for r in p['subjects']:
            if 'ref' not in r:continue
            d=fast(open_pin(r['ref']))
            assert d['verified'] and d['identity']==FIX and d['seed']==r['seed']
            if r['status']!='accepted':continue
            u=p['db'][f"{r['seed']}-{r['act']}-d3"]
            w=d['world']
            assert u['tape']==w['tape'][:u['menus'][-1]['step']]
            assert u['start']==next(t['ov_pre'] for t in w['rows'] if t['step']==u['step'])
            for m in u['menus']:assert w['tape'][m['step']]==m['history']
            if role!='five':
                roots,pref,sel=decide_window(w,r['seed'],r['position'])
                assert roots==r['root'] and pref==r['preferred'] and sel
                assert [m['step'] for m in sel[1][:3]]==r['chosen']
    for g in names:
        assert materialize(g)==observe(g)
        print('local receipts',g,flush=True)

def verify10():
    gc.disable()
    if (R/'manifest.json').exists():
        for k,v in frozen('manifest.json').items():assert sha(R/k)==v
    if '--deep' in sys.argv:
        from rp_seal10 import fileid,ThreadPoolExecutor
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
    data=check_choices()
    if '--setup' in sys.argv:
        if '--local' in sys.argv:local(data,['PN','HP'])
        return
    long=frozen('coverage.json')['five']
    raw_main(data['held'],observe('A'),observe('B'))
    for unit in ('N','H'):matches(phase_tables(unit))
    from rp_cases10 import book
    assert cases()==frozen('cases.json.gz')
    assert book(frozen('cases.json.gz'))==(R/'cases.md').read_bytes()
    matches(end_tables(long))
    from rp_margins10 import extra_tables
    matches(extra_tables())
    if '--local' in sys.argv:local(data,[g for g in OWNER if long or OWNER[g]!='five'])
    print('all selections, independent contrasts, diagnostics and matrices matched',flush=True)
if __name__=='__main__':verify10()
