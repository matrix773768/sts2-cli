"""Aggregate only matched evidence, retaining the complete preselection ledger."""
from timed8 import locked as selection,needs_repeat
from cohort8 import verify
from ctx8 import *
from collections import Counter,defaultdict
import stats8,math,statistics
def validate(b,k,tag,reader,rep):
    z=b.get('results'if not rep else'repeat',{}).get(k)
    if not z:return 'missing'
    if z.get('error'):return 'error'
    if z.get('arm')!=k or not z.get('clock'):return 'receipt'
    v=reader.get('repeated'if rep else'arms',{}).get(k)
    if v is None:return 'unread'
    if not v.get('ok'):return 'cold-failure'
    assert len(z['tape'])==v['count']==len(z['bills'])>0
    assert sum(z['bills'])==z['loss']and z['death']==(z['settled']==0)
    assert len(z['hashes'])==1+v['count']
    t=z['clock']
    assert t['end'][0]-t['start'][0]==t['wall']>0 and t['end'][1]-t['start'][1]==t['cpu']>=0
    if k in ('P','W'):assert z['proof']and z['proof_wall']>0 and z['host']
    else:
        assert z['full']['loss']==z['loss']and z['full']['dead']==int(z['death'])
        assert z['full']['paid'] and z['paid']==z['bills']and z['quotes']and z['off']==0
        assert v['steps']==v['count']and v['digest']
    return 'ok'
def slim(z):
    return dict(loss=z['loss'],dead=int(z['death']),drink=z['drink'],discard=z['discard'],steps=len(z['tape']),
                wall=z['clock']['wall'],cpu=z['clock']['cpu'],limited=0)
def collect(label,version,root):
    tag,arm,rows,pool=selection(label)
    clock=Counter();fired=Counter();obs=[];items=[];alts=Counter()
    timing=[];failed=[];counts=Counter()
    anchor=Z/'paired'/label
    warm=read(anchor/'0.gz')
    assert warm['key']==rows[0]['key']and warm['tag']==tag
    order=('P'if label=='balance'else'PW')+arm
    for j,t in enumerate(rows):
        if j==0:continue
        p=anchor/f'{j}.gz';c=Z/f'cold/{version}/{label}/{j}.gz'
        v=read(p)if p.exists()else{};cold=read(c)if c.exists()else{}
        if v:
            assert v['tag']==tag and v['key']==t['key']and set(v['results'])==set(order)
            assert v['order']==order[j%len(order):]+order[:j%len(order)]
            assert needs_repeat(v['results'],arm)==('repeat'in v)
        if cold:assert cold['record']==hashfile(p)and cold['key']==t['key']
        out=dict(t,j=j,source=label,new=arm)
        status={k:validate(v,k,tag,cold,False)for k in order}
        out['status']=status;out['common']=all(z=='ok'for z in status.values())
        z=v.get('results',{}).get(arm,{})
        out['quoted']=int(bool(z.get('quotes')and z['quotes'][0].get('path')))
        out['done']=int(status[arm]=='ok')
        if out['done']:
            a=cold['arms'][arm];fired.update(a['fired']);counts['requote']+=a['replayed']
            if a.get('side'):alts[a['side'][3]]+=1
            obs.extend([[j,*x]for x in a['observed']])
            for q in z['quotes']:
                counts['quotes']+=1
                for k in ('nodes','edges','forced','deal','slow','rows','trials','open','closed','trunc','discarded','hits','dead','generated'):
                    counts[k]+=q[k]
                for k in ('inner','inner_open','advanced'):counts[k]+=q.get(k,0)
                u=q.get('replay')
                if u is not None and q['args'][-1] in (192,202,212):
                    counts['reviewed']+=int(u['compare']>0)
                    counts['screen_out']+=int(u['states']==33)
                    counts['reruns']+=u['visits']
                    counts['swaps']+=u['changed']
                if 'laws'in q:
                    hits,built,kept=q['laws'];counts['saved']+=hits;counts['built']+=built;counts['kept']=max(counts['kept'],kept)
            for k,value in zip(('execution','adapter','menu','search','recovery'),z['split'],strict=True):clock[k]+=value
        else:failed.append([j,t['rank'],status[arm],z.get('error','')[-260:],cold.get('arms',{}).get(arm,{}).get('error','')[-260:]])
        for k in order:
            if status[k]!='ok':continue
            r=v['results'][k];out[k]=slim(r);clock[k+'proof']+=r.get('proof_wall',0)+r.get('receipt_ns',0)+r.get('full_ns',0)
        out['fast']=0;out['retest']=0
        if 'P'in out and arm in out:
            ratio=out[arm]['wall']/out['P']['wall']
            out['ratio']=ratio
            out['fast']=int(ratio<=20)
            if 'repeat'in v:
                q=v['repeat']
                out['retest']=1
                ok=all(validate(v,k,tag,cold,True)=='ok'for k in ('P',arm))
                if ok:
                    out['second']={k:slim(q[k])for k in ('P',arm)}
                    repeat=out['second'][arm]['wall']/out['second']['P']['wall']
                    out['ratio2']=repeat
                    out['stable']=all(q[k]['tape']==v['results'][k]['tape']and q[k]['bills']==v['results'][k]['bills']for k in ('P',arm))
                    out['fast']=int(out['fast'] and repeat<=20 and out['stable'])
                else:out['fast']=0
        items.append(out)
    obj=dict(tag=tag,label=label,arm=arm,items=items,failed=failed,clock=dict(clock),fired=dict(fired),alternate=dict(alts),obs=obs,counts=dict(counts),
             service_ns=warm['service_ns'],prewarm_ns=warm['prewarm_ns'])
    save(f'study/{root}-{label}.gz',obj)
    print('checked',label,len(items),sum(v['quoted']for v in items),sum(v['done']for v in items),sum(v['fast']for v in items),
        'repeat',sum(v['retest']for v in items),'fail',len(failed),len(obs),sum(v[4]==0 for v in obs),timestamp())
    return obj
def evidence(it,arm):
    def col(v,key):return {k:v.get(key,{}).get(k,'')for k in ('loss','dead','drink','discard','steps','wall','cpu')}
    out=[]
    for r in it:
        q={k:r[k]for k in ('source','j','rank','donor','area','room','lanes','old','held','prior','quoted','done','fast','retest')}
        for a in ['P','W',arm]:
            h='math' if a==arm else a
            q[h+'_state']=r['status'].get(a,'not_planned')
            for k,v in col(r,a).items():q[h+'_'+k]=v
        for k in ['ratio','ratio2','stable']:q[k]=r.get(k,'')
        for a in ['P',arm]:
            for k,v in col(r.get('second',{}),a).items():q[('math'if a==arm else a)+'_repeat_'+k]=v
        out.append(q)
    return out
def build(label,version='cold',root='valid'):
    data=collect(label,version,root);a=data['arm'];items=data['items']
    paired=stats8.times(items,a)
    print('clock',paired.get('peak'),paired.get('ratio'),len(paired.get('over',[])))
    if label!='balance':
        analysis=stats8.analyze(items,a)
        print(analysis['cluster'].get('Normal'))
        analysis['by_target']={str(l):stats8.summary([r for r in items if min(r['lanes'],3)==l],a)for l in (1,2,3)}
        save(f'study/{root}-{label}-stats.gz',analysis)
    if not label.startswith('dry'):
        csv8(D/('PAIRED.csv'if label=='transfer'else'EXTRA.csv'),evidence(items,a))
if __name__=='__main__':build(*sys.argv[1:])
