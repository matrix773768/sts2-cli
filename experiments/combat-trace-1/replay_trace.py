"""One worker, fixed entries only. Repeat with the observer; do not supply a new trajectory."""
from trbase import *
import polab as lab,poentry,spec,work
def target(label):
    code,arm=label[0],label[1:]
    tag,i,j,at=CASES[code]
    if code=='A':
        v=read(T/'deep.gz');q=v['q'];b=v['b']
        assert q['seed']==b['seed'] and v['entrance']==b['hash']
        return b,spec.config(arm),q if arm=='P' else None,dict(board=q['world']['audit_root_public']['board'],step=at),v['ref']
    x=work.get(Q/'runs'/tag,i,arm);q=x['data'][j]
    source='Dfight' if tag=='fights' else 'Droot'
    d,role=work.retrieve(source,i)
    sample=x['row']['sample']
    entry=sample[0] if sample else j
    assert entry==dict(B=15,C=11,D=5)[code] and (sample is None or sample[1]==at)
    b=poentry.encounter(d,entry)
    cold=Q/'cold/check4'
    key=f'{tag}-{i}-{j}'
    info,=[v for v in read(base.X/'case-data.json') if v['tag']==tag and v['i']==i and v['j']==j]
    assert info['seed']==b['seed']==q['seed'] and info['entrance']==entry and info['at']==at
    assert info['prefix']==sig(b['prefix'])
    cv=read(cold/('public-'+key+'.gz'))
    coldrow,=[v for v in read(base.X/'cold.json')['rows'] if v['job']==[tag,i,j,arm,True]]
    coldq=spec.unpack(cold/(coldrow['path']+'.br'),coldrow['sha'])
    public=next(v for v in coldq['world']['por']['public'] if v['step']==at)
    assert sig(public)==info['public'] and all(public[k]==v for k,v in cv.items())
    assert semantics(q)==semantics(coldq)
    return b,x['configs'][j],q,cv,coldrow['sha']
def rm(d,*keys):return {k:v for k,v in d.items() if k not in keys}
def scrub(x):
    if isinstance(x,dict):return {k:scrub(v) for k,v in x.items() if k not in ('trace1','native_profile','elapsed3','price_sec','generation_ns','seconds','cpu','ns') and not k.endswith(('_ns','_s','_us'))}
    if isinstance(x,list):return [scrub(v) for v in x]
    return x
def semantics(q):
    w=q['world'];r=q['result'];p=q['proof']
    return {k:sig(scrub(z)) for k,z in dict(
        actual=[w[name] for name in ['tape','settled','ov_end','ov_fights','act2_milestones','hash','audit_root_public','cards']],
        decisions=w['search_log'],b=r['b_receipts'],c=r['c_receipts'],d=w['por']['additional'],
        proof=[p[k] for k in ['trace','settlement','counts','boundary']],lanes=q['lanes']).items()}
def root(q):return q['world']['search_log'][0]
def run(tag,build,*labels):
    assert tag.isalnum() and build.isalnum()
    inputs=list(labels) or RUNS
    assert all(x in RUNS for x in inputs)
    folder=T/'runs'/tag
    assert not folder.exists()
    guard(550e6)
    e=lab.engine('a2')
    assert e['sha256']==PIN
    if build!='base':
        e=read(T/'build'/build/'meta.json')['binary']
        assert fh(A/e['path'])==e['sha256']
    m=read(U/'build.json');m['binary']=e
    put(folder/'build.json',m);put(folder/'start.json',dict(at=now(),build=build,cases=inputs))
    lab.Q=HOME;lab.put=put;lab.safe=lab.check=guard
    lab.boot(folder,None,6)
    for key in inputs:
        guard()
        b,c,old,public,ref=target(key)
        assert c['mode']==2 and c['identity'] and c['variant']==6
        assert public['step']==CASES[key[0]][3] and sum(z['hp']>0 for z in public['board']['enemies'])==1
        a=orjson.loads(lab.encode(poentry.battle(b,c)))
        w=a['world'];r=root(a)
        assert a['verified'] and a['verification']=='FULL' and r['step']==public['step']
        if r['step']==0:assert w['audit_root_public']['board']==public['board']
        else:assert w['por']['public'][0]['board']==public['board']
        if not key.endswith('Ref'):spec.checkall(a,c,True)
        else:assert c['cap']==384 and r['stats']['steps']<=384
        path=folder/(key+'.gz')
        put(path,a)
        result=semantics(a)
        if old:
            prev=semantics(old)
            assert prev==result,(key,[k for k in prev if prev[k]!=result[k]])
        if build!='base':
            actual=read(T/'baseline.json')['rows'][key]
            assert result==actual['semantic']
            assert 'trace1' in r
        row=dict(label=key,config=sig(c),frozen=ref,public=sig(public),binary=e['sha256'],semantic=result,
            steps=r['stats']['steps'],count=r['count'],proof=fh(path),full=True,discrete_diff=0,score_diff=0)
        put(folder/(key+'.json'),row)
        print(now(),key,r['stats']['stops'],r['count'],r.get('chosen'),r.get('chance_override'),flush=True)
    form=dict(tag=tag,rows={k:read(folder/(k+'.json')) for k in inputs},at=now())
    put(folder/'done.json',form)
    if build=='base' and inputs==RUNS:put(T/'baseline.json',form)
