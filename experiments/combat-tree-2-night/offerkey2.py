"""Isolate the observation-index effect. No tuning or replacement of a held result."""
from transfer2 import *
from rungs import measures,spread
import csv
from statistics import median
def identity(label='v35p',ref='v30'):
    old=get(ref+'/build.json');new=get(label+'/build.json')
    assert old['lib']==new['lib'] and new['tags']==old['tags']+['offerkey']
    f=(OUT/ref/'experiment.rs').read_bytes()
    k=b'for k in [0,8,16,24,32,56,64,112,120,152,232,280,376]{'
    assert f.count(k)==1
    assert f.replace(k,k.replace(b'120,152',b'120,136,152'))==(OUT/label/'experiment.rs').read_bytes()
def plan(v):
    t={}
    for k in ('F','L','M','N','U','R2','X','S','J2','V','O','T'):
        if k in v:t[k]=v[k]
    t['D']=[d[:10]+d[16:]for d in v['D']]
    t['I']=[[d[1]]+d[4:]for d in v['I']]
    return t
def consistent(actual,ref):
    for what in ['paid','won','last','salt']:assert actual[what]==ref[what]
    for d,e in zip(actual['steps'],ref['steps'],strict=True):assert d[:10]+d[16:]==e[:10]+e[16:]
    for d,e in zip(actual['info'],ref['info'],strict=True):assert d[1:2]+d[4:]==e[1:2]+e[4:]
def compare(label='v35p',ref='v30',case='19857'):
    identity(label,ref)
    r,=[r for r in roots()if r['rank']==case]
    data=[];keys=contestants()
    first=get(f'transfer/solo/{case}-0.gz')
    with service(ref)as a,service(label)as b:
        for p in (a,b):quote2(p,oldrows()['5777'],limb(24))
        for phase in range(2):
            agents=[(ref,a),(label,b)]
            if phase:agents.reverse()
            for version,h in agents:
                v=quote2(h,r,limb(58),99)
                j=decode(v)
                save(f'{label}/index-{version}-{phase}.gz',v)
                if not phase and version==ref:master=plan(v)
                assert plan(v)==master
                d=first['runs']['E58']['steps'][0]
                assert d[:10]+d[16:]==v['D'][0][:10]+v['D'][0][16:]
                row=dict(version=version,phase=phase,rank=case,raw=j['raw'],states=j['extra_nstates'],miss=j['failed'],
                    collisions=v['ZC'][0][0],first_ms=j['extra_first']/1e6,prepare_ms=j['extra_prep']/1e6,
                    wall_ms=v['wall']/1e6,action=j['word'],n=j['length'],quote=j['quote']/1e9,
                    fingerprint=sha(raw(master)))
                print(row,flush=True);data.append(row)
        fresh={}
        for arm,c in keys.items():
            v=expense(b,r,c,first['salt'])
            consistent(v,first['runs'][arm])
            fresh[arm]=v
        save(f'{label}/native-math-{case}.gz',fresh)
    table('OFFER-INDEX.csv',data)
def panel(label='v35p',ref='v30'):
    identity(label,ref)
    arr=iter(roots())
    def run(index):
        with service(label)as b:
            for r in arr:
                x=r['rank'];f=f'{label}/same/{x}.gz'
                if (OUT/f).is_file():continue
                origin=get(f'transfer/solo/{x}-0.gz')
                cases={}
                for k,c in contestants().items():
                    y=expense(b,r,c,origin['salt'])
                    consistent(y,origin['runs'][k])
                    cases[k]=y
                save(f,cases)
    with ThreadPoolExecutor(4)as t:list(t.map(run,range(4)))
    print(len(roots()),sum(len(y['steps'])for r in roots()for y in get(f"{label}/same/{r['rank']}.gz").values()))
def extra_native(label='v35p'):
    # Separate single-input diagnostic only. No mixing with the 60 donors.
    r,=[r for r in roots()if r['rank']=='19857']
    physical2.experiment('indexlive',label,[r],'PrAS',{'S':limb(58)},False,receipt=pin(OUT/'transfer.json'))
    info=get('indexlive/1.gz')
    for rep in ['results','repeat']:
        if rep not in info:continue
        for name,v in info[rep].items():
            assert not v.get('error'),v.get('error')
            print(rep,name,v['loss'],v['clock']['wall']/1e6,v['clock']['wall']/info[rep]['P']['clock']['wall'])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
