"""Manifest-only sampling, freeze before opening historical retest outcomes."""
from hostactive import *
from stages import ITERS
CELLS={'1Weak':1,'1Normal':1,'1Elite':6,'2Elite':7,'1Boss':7,'2Boss':8,'2Normal':5,'2Weak':3}
NATIVE=CELLS
def displayed():
    import re
    return {int(v)for d in [cx.DOC,ss.DOC,ro.DOC,d2.DOC]for f in d.glob('*.md')
        for v in re.findall(r'w(\d{3})[12](?:Weak|Normal|Elite|Boss)',f.read_text('utf8'))}
def choose():
    marked=displayed()
    assert not any(int(k[1:4])in marked for k in get('questions.json')['keys'])
    b={k:v for k,v in get('roles.json')['groups']['h'].items()if v['i']not in marked}
    listing=manifest()
    grid=defaultdict(list)
    for path in listing:
        if not path.startswith('run01/grid/h48/')or not path.endswith('.gz'):continue
        label=Path(path).stem
        name=label.split('-')[0]
        if name in b:grid[name].append(label)
    options={}
    for cell,n in CELLS.items():
        options[cell]=[dict(r,keys=sorted(grid[k]))for k,r in b.items()if r['cell']==cell and len(grid[k])==2 and k+'-0'in grid[k]]
        if cell in ('1Weak','1Normal'):
            options[cell+'C']=[dict(r,compat=True)for k,r in b.items()if r['cell']==cell and not grid[k]and 'run01/base/'+k+'.gz'in listing]
    assigns={}
    def fill(slot,seen):
        key=slot[0]
        for a in sorted(options[key],key=lambda v:sha(raw(['two',slot,v['id']]))):
            i=a['i']
            if i in seen:continue
            seen.add(i)
            if i not in assigns or fill(assigns[i][0],seen):
                assigns[i]=(slot,a)
                return True
        return False
    for key in options:
        for j in range(CELLS.get(key,2)):assert fill((key,j),set()),(key,j)
    roots=[];native=[]
    for (key,j),r in assigns.values():
        if key in CELLS:roots.append(r)
        if j<NATIVE.get(key,2):native.append(r)
    assert len(roots)==sum(CELLS.values())and len(native)==len(assigns)==len(roots)+4
    ordered=lambda rows:sorted(rows,key=lambda v:sha(raw(['entrance',v['id']])))
    # Dedicated M regression from historical development, never pooled with H.
    compact=[]
    for k,r in sorted(get('roles.json')['groups']['e'].items()):
        f='base/'+k+'.gz'
        if 'run01/'+f not in listing or any(r['i']==x['i']for x in compact):continue
        if historical(f).get('result',{}).get('arm')=='M':compact.append(r)
        if len(compact)>=3:break
    assert len(compact)==3
    return dict(roots=ordered(roots),native=ordered(native),compact=compact,source=digest(OUT/'roles.json'),displayed=sorted(marked),
        criterion='h48 manifest only. Two archived H decision keys. Four additional A1 ordinary without grid for codec compatibility. One entry per donor, augmenting matching by fixed digest.')
def files():
    ks=['start.json','roles.json','pilot.json','parity.json','questions.json','catalog.json','medium-bound.json','plan.json']
    ks+=['bin/q1/pin.json','bin/q1/tree9.exe','transfer/tr1/pin.json']
    return {k:digest(OUT/k)for k in ks}
def locked():
    verify()
    x=get('freeze.json')
    assert x['files']==files()
    for k,v in x['code'].items():assert digest(HOME/k)==v,k
    assert digest(DOC/'LOCK.md')==x['terms']
    return x
def lock():
    verify()
    assert git('rev-parse','HEAD').strip()==HEAD
    assert not git('diff','--cached','--name-only')
    plan=choose()
    save('plan.json',plan)
    modes=ITERS+['more','rank:16','floor','reduced']
    costs=['same','mass4','open4','joint4','rank','rank:16','more','floor','reduced']
    w=dict(at=now(),head=HEAD,code=code(),files=files(),terms=digest(DOC/'LOCK.md'),roles=digest(OUT/'roles.json'),
       historical='TREE8 research DEV h only. No new authorization. Exclude past retest, debug, displayed witnesses and every NAT512 key.',
       engines=dict(pins=HISTORY,weights=WGT,b7=PIN,tree10=ten.get('freeze.json')['binds']['exe'],setup=BIND),
       seeds=[0xc9b1000000000000,0xc9b2000000000000],select=8,score=16,modes=modes,inverse=costs,
       primary='joint4',opponent='rank',cut=12,tag='q1',fixed=CFG['same'],rank=CFG['rank0'],
       fuel=dict(floor=1500,reduced=16000,more=62500),controls=['shuffle4','mask4','mass4','open4','stop','restore'],
       native=['P','T','fix','pair','extend','same','rank','joint4','floor','b7'],native_build='tr1',
       bootstrap=dict(seed=451907,n=8192,unit='donor',weights='all roots; secondary equal donors; deletion by donor'),
       metric='paired mean U=HP+48*survival before postheal, preselected roots, zero on same commitment, no missing imputation',
       tiers=[5,10,20],tree10=ten.get('freeze.json')['cfg'])
    info(len(plan['roots']),Counter(v['cell']for v in plan['native']),save('freeze.json',w))
    locked()
if __name__=='__main__':
    if sys.argv[1]=='lock':lock()
    else:
        p=choose()
        info(Counter(v['cell']for v in p['roots']),Counter(v['cell']for v in p['native']),[v['id']for v in p['compact']])
