"""Public roots only. Pinned historical cases and a disjoint, deterministic M2 DEV prefix panel."""
from ctx4 import *
FIX=[955071,976563,959483,954421,967891]
# Encounter, deck, number of complete public turns before observation, prefix controller.
SPEC=[(7,1,0),(7,1,0),(7,1,1),(7,1,2),(7,1,3),(7,1,4),
      (7,3,0),(7,3,1),(7,3,3),(0,1,0),(0,1,2),(0,1,4)]
def plan4():
    ids=domain('dev')[118:130]
    return [dict(name=f'P{j:02}',s=s,i=i,cell=k,turns=t)for j,(s,(i,k,t))in enumerate(zip(ids,SPEC,strict=True))]
def prefix(p,m,r):
    inp=req(r['s'],r['i'],r['cell']);f,=p(**inp)
    g=live3.assemble(f);s=g.init;seq=[];trace=[];hp=64
    while f['board']['turn']<=r['turns']:
        menu=check.compare(g,s,m,f);codes={live3.encode(g,a):a for a in menu}
        code=next(k for k in [4,3,2,1,13,5,6]if k in codes)
        a=codes[code];idx=menu[a];nf,=p(actions=[idx])
        y,c,w,d=check.audit_edge(g,s,a,m,hp,nf)
        seq.append(idx);trace.append([sha(raw(f)),code,c,w,d])
        if y is None:return dict(**r,failed='terminal',inp=inp,tape=seq)
        s=y;f=nf;hp-=c
    st=live3.pack(g,s)
    return dict(**r,inp=inp,tape=seq,history=trace,frame=sha(raw(f)),st=st,hp=hp,mask=g.mask,
                public=sha(raw([st,hp,sorted(live3.encode(g,a)for a in check.compare(g,s,m,f))])))
def source4():
    assert git('rev-parse','HEAD')==BASE4 and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--cached','--name-only')and not (DL/'lock.json').exists()
    unlock()
    meta=read(H3/'manifest.json')
    def verify(v):
        path=L.parent/v['path'];assert hashfile(path)==v['sha256'];return path
    index=verify(meta['files']['index']);seal=read(verify(meta['files']['seal']))
    assert seal['index']==meta['files']['index']
    for k,h in seal['light'].items():assert hashfile(R/k)==h
    with gzip.open(index)as f:allrefs={r['path']:r['sha256']for r in map(json.loads,f)}
    paths=[Z3/f'{d}/{s}.gz' for s in FIX for d in ('main','proof/main-')if d=='main']+[Z3/f'proof/main-{s}.gz'for s in FIX]
    paths+=[Z3/'build/x2'/k for k in ['roll.exe','code.rs','meta.json']]
    for p in paths:assert hashfile(p)==allrefs[p.relative_to(L.parent).as_posix()]
    assert build3.streamlined().encode()==(Z3/'build/x2/code.rs').read_bytes()
    paths.extend([dp.K/'build/k8/dp.exe',M/'build/q1/roll.exe',J/'build/g3/lab.exe'])
    for p in paths[-3:]:assert hashfile(p)==read(Z3/'open.json')['files'][str(p.relative_to(W))]
    rawref=subprocess.check_output([sys.executable,'-B','-X','utf8',KIT4/'check.py',D3/'DIAGNOSTIC.csv'])
    assert rawref.splitlines()==(KIT4/'reference.csv').read_bytes().splitlines()
    return {str(p.relative_to(W)):hashfile(p)for p in paths+[D3/'DIAGNOSTIC.csv',H3/'manifest.json',KIT4/'START-HERE.md',KIT4/'check.py',KIT4/'reference.csv',Z2/'spaces.gz']}
def main():
    obj=dict(start='2026-12-26T15:20:56+08:00',head=BASE4,parents=source4(),panel=plan4(),fixed=FIX,gate=gate(),at=now(),source=src4(),status=git('status','-sb'),
        rule='A10 Ironclad. No data beyond observed root sent to solver. M2 DEV 118..129 in order, play Bash, Strike, Shrug, Defend then end with right priority. No replacement. One enemy turn after D2. D2/D3 and D5 historical roots. No fresh runs.')
    print(put4('open.json',obj));put4(D4/'OPEN.json',obj)
    data=[]
    for s in FIX:
        r=read(Z3/f'main/{s}.gz');q=read(Z3/f'proof/main-{s}.gz')
        assert q['root']==r['public'] and q['lo']==q['hi']and q['mass']=='0'
        data.append(dict(name=str(s),public=r['public'],hp=r['hp'],st=r['root'],mask=4,inside=r['inside'],i=7))
    p=Probe('g3');m=Unit('w')
    try:
        for r in obj['panel']:data.append(prefix(p,m,r))
    finally:p.close();m.close()
    for r in data:
        print(r['name'],r.get('hp'),r['st'][0],r['st'][1],r['st'][2])if 'st'in r else print(r)
    print(put4('roots.gz',data))
if __name__=='__main__':main()
