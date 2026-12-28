"""Small, explicit replay commands. Read frozen evidence; never append to a historical run."""
import transfer2 as tr
from tnenv import *
from orchard import service,executable,quote2,decode,dist2,Setup,expense,verify_weight
import make2,re
REFERENCE=LOG/'combat-tree-2-night/run01'
KEY='v30 v32 v35 v35p v36 v37 v39 v41 v43 v50 w4 v51 v52 v54 v55c w5 w6 h2 v62 hx2 hn2a jn1'.split()
def source(tag):
    assert tag in KEY
    f=REFERENCE/tag;v=get(f/'build.json')
    assert digest(f/'full.exe')==v['binary'] and digest(f/'experiment.rs')==v['source']
    if v['service']:assert digest(f/'service.exe')==v['service']
    assert {k:digest(f/'engine'/k)for k in v['lib']}==v['lib']
    t=v['tags'];s=make2.host(t)
    builds=make2.engine(t)
    assert sha(s.encode())==v['source'],(tag,'front')
    assert {k:sha(z.encode())for k,z in builds.items()}==v['lib'],(tag,'engine')
    return v
def catalog(name='recipes',mode='check'):
    out=[]
    for k in KEY:
        guard()
        f=REFERENCE/k
        try:z=source(k)
        except AssertionError:
            print(k,'old tag differs',flush=True)
            if k in ('v30','v32','v35','v35p','v50','w4','v55c','hx2'):raise
            continue
        exe=f/'tests.exe'
        p=subprocess.run([exe,'--test-threads=1'],stdout=-1,stderr=-2,cwd=f,timeout=120)
        if mode=='write':save(f'{name}/{k}.txt',p.stdout)
        last=p.stdout.decode('utf8','replace').strip().splitlines()[-1]
        print(k,last,flush=True)
        m=re.search(r'(\d+) passed; (\d+) failed; (\d+) ignored; .*?(\d+) filtered out',last)
        assert m
        a,b,c,e=map(int,m.groups())
        out.append(dict(tag=k,options=' '.join(z['tags']),lib=sha(raw(sorted(z['lib'].items()))),
            source=z['source'],exe=z['binary'],service=z['service'],unit=pin(exe),
            passed=a,failed=b,ignored=c,filtered=e))
    if mode=='write':table('RECIPES.csv',out)
def rebuild(tag='v30',new='check30'):
    assert new.isalnum()and not(OUT/new).exists()
    p=source(tag);make2.build(new,p['tags'])
    a=OUT/new;b=REFERENCE/tag
    for name in ('engine','driver'):
        if not(b/name).exists():continue
        left={f.name:digest(f)for f in (a/name).glob('*.rs')}
        right={f.name:digest(f)for f in (b/name).glob('*.rs')}
        assert left==right and left
    assert (a/'experiment.rs').read_bytes()==(b/'experiment.rs').read_bytes()
    print('sources including service agree',new)
def run(rank='4',arms='G1,W0,D1,E24,E58,E100,Rotate',shift='0',build='v30'):
    assert build.isalnum()and OUT==REFERENCE
    assert digest(OUT/'transfer.json')=='0fc77e9efdc48757331cc6c8351e320c3a8fd6a9c7b0e3250df128569a90a460'
    assert tr.spec()==get('transfer.json')
    q=int(shift);assert 0<=q<tr.K and rank.isdecimal()
    row,=[r for r in tr.roots()if r['rank']==rank]
    f='solo' if not q else 'batch'
    saved=get(f'transfer/{f}/{rank}-{q}.gz')
    seed=number(tr.SALT,row['key'],q)
    assert seed==saved['salt'] and saved['key']==row['key']
    assert verify_weight('G1')==G1HASH
    assert get(build+'/build.json')['source']==source('v30')['source']
    assert pin(executable(build))==get(build+'/build.json')['binary']
    with service(tr.OLD)as og,service(Z/'shareTree')as sh,service(build)as h:
        for a in arms.split(','):
            expected=saved['runs'][a]
            if a in tr.LEGACY:
                actual=tr.timing_old(og,sh,row,a,seed)
            else:
                cfg=tr.contestants()[a]
                y=quote2(h,row,cfg)
                d=decode(y);m=dist2(y)
                print('quote',a,round(d['quote']/1e9,5),'D2 / D3',round(m['reach2'],5),round(m['reach3'],5))
                actual=expense(h,row,cfg,seed)
                assert d['word']==actual['steps'][0][3]and d['length']==actual['steps'][0][4]
            assert actual['paid']==expected['paid']and actual['won']==expected['won']
            for aa,bb in zip(actual['steps'],expected['steps'],strict=True):assert aa[:6]==bb[:6]
            s=actual['steps'][0]
            print(a,rank,q,'win',actual['won'],'paid',actual['paid'],'opening',list(s[3].to_bytes(s[4],'little')))
def boss(stage='south',key='59_7',arm='Press'):
    assert stage in ('north','south') and arm in ('Tree','Press','Rotate','Leaf','Long')
    spec=get(f'{stage}/lock.json')
    assert re.fullmatch(r'\d+_\d+',key)and key in spec['keys'] and key!='44_6'
    v=get(f'{stage}/{key}-{arm}.gz')
    assert v['ok']and v['build']in KEY
    source(v['build'])
    with service(v['build'])as h:
        for step in v['calls']:
            s=v['steps'][step['index']]['s']
            t=quote2(h,v['initial'],Setup(**v['cfg']),0,s)
            d=decode(t)
            assert t['F']==step['offers']and d['word']==step['d']['word'] and d['length']==step['d']['length']
    print('public decisions',arm,key,len(v['calls']),v['won'],v['paid'])
if __name__=='__main__':
    {'catalog':catalog,'rebuild':rebuild,'run':run,'boss':boss}[sys.argv[1]](*sys.argv[2:])
