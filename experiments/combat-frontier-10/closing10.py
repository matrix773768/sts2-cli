"""Check extra tables and reconstruct cross-policy symmetric effects with explicit cell weights."""
from lab10 import *
import orjson
def data(p):return orjson.loads(gzip.decompress(p.read_bytes()))
def check():
    import gc
    gc.disable()
    verify('BASE');verify('CROSS');verify('EXTRA');verify('DIAGNOSEJOB')
    assert get(D/'REFERENCE-CHECK.json')['fullSemantic']==154
    f=rows(D/'FIGHTS.csv');bases={(v['id'],v['method']):int(v['hp'])for v in f}
    assert len(bases)==1386
    weights=Counter(v['cell']for v in f if v['method']=='Plan')
    cross=rows(D/'CROSSED.csv');summary=rows(D/'CROSS-BY.csv')
    assert len(cross)==616 and len({(v['id'],v['exp'])for v in cross})==616
    values=Counter();rehydrated=0
    for v in cross:
        a,b=v['exp'].split('-');k=v['id'];hp=int(v['hp'])
        assert bases[k,a]==int(v['firstArm'])and bases[k,b]==int(v['laterArm'])
        if int(v['run']):
            p=data(W/'mixed'/v['exp']/(k+'.gz'))['proof']
            assert p['native']['settled']==p['frames'][-1]['settled']==hp
            rehydrated+=1
        if not int(v['distinct']):assert hp==bases[k,b]
        else:assert int(v['run'])
        values[v['exp']]+=hp/(4*weights[v['cell']])
    assert rehydrated==240
    for arm in ('N1','Plan','N2'):
        values[arm]=sum(int(x['hp'])/(4*weights[x['cell']])for x in f if x['method']==arm)
    for arm in ('N1','Plan'):
        u,v=values['N2-'+arm],values[arm+'-N2']
        t={r['term']:float(r['mean'])for r in summary if r['ref']==arm}
        for x in [arm,'N2','N2-'+arm,arm+'-N2']:assert abs(values[x]-t[x])<1e-9
        assert abs(t['firstSymmetric']-(u-v+values['N2']-values[arm])/2)<1e-9
        assert abs(t['laterSymmetric']-(v-u+values['N2']-values[arm])/2)<1e-9
    temp={}
    for r,i,u,h,p in data(W/'extra_outcomes.gz'):
        assert (r,i,u)not in temp
        temp[r,i,u]=h
    assert len(temp)==3904
    follow=rows(D/'TOP-TWO.csv')
    assert len(follow)==len(set((q['root'],q['seed'])for q in follow))==288
    for q in follow:
        k=q['root'];a=int(q['first'])
        for field,summaryKey in [('runner','hp'),('scalar','fresh')]:
            b=int(q[field])
            assert sum(temp[k,a,u]-temp[k,b,u]for u in range(16))==16*float(q[summaryKey])
    assert abs(st.fmean(float(q['fresh'])for q in follow)-get(D/'CONFIDENCE.json')['primaryRepeat'][0])<1e-12
    assert len(rows(D/'PRECISION.csv'))==288
    for z in ('forward','backward'):
        v=get(H/'matches'/z/'E.json')['identity']
        assert not v['denied']
    for q in (H/'batch').glob('*.json'):
        assert all(x['code']==0 for x in get(q)['jobs'])
    health=get(D/'BATTLECHECK.json')
    assert health['counts']['unique']==729 and health['counts']['submitted']==1386
    assert 0<health['match']<.1
    x=rows(D/'RESIDENT.csv')
    assert not any(int(t['over'])for t in x if t['method']=='N2')
    result=dict(clock=guard(),arms=dict(values),swaps=len(cross),rehydrated=rehydrated,
        timed=len(f)*2,paired=len(temp),control=sum(health['control'].values()),
        labelCounts={v['stage']:int(v['tickets'])for v in rows(D/'LABELS.csv')})
    log(D/'CLOSING.json',result);print(result)
if __name__=='__main__':check()
