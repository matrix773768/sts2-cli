"""Offline control and native verification. One three-binary FULL proof per distinct complete sequence.
Per-submission checks and the immutable pair audit still run even if several arms share a proof."""
from hub7 import *
import evidence7 as audit
from verify_f6 import stable as stable6
def stable(x):
    if type(x)is dict:return {k:stable(v)for k,v in x.items()if k not in ('network7','proof','proof_time',
        'native_profile','batch_seconds','wall','price_sec','verified','proposer') and not k.endswith('_ns')}
    if type(x)is list:return [stable(y)for y in x]
    return x
def semantic(z):
    x=z.get('result');c=z.get('control')
    if c:
        t=(c['tape'],c['settled'],c['won'],c['drink'],c['discard'],c['paid'],c.get('backend'),c['proof']['boundary'])
    else:
        w=x['world'];r=x['result']
        t=(w['search_log'],w['settled'],w['ov_end'],w['status'],w['tape'],w['audit_root_public'],w['por']['additional'],
           w['por']['cHead'],r['b_receipts'],r['c_receipts'],x['lanes'])
    return [z['case'],z['b'],z['mode'],z['cfg'],stable(list(t))]
def lens(z):
    if 'control'in z:
        c=z['control']
        return c['tape'],c['settled'],c['won'],c['proof']['boundary']['end']
    w=z['result']['world'];s=w['settled'][0]
    assert w['steps']==len(w['tape'])and s['win']==(w['status']!='Death')and w['ov_fights'][0]['entry']==z['b']['public']
    return w['tape'],s['hp'],s['win'],w['ov_end']
def validate_native(z,proof,reason=audit.early):
    tape,hp,won,ending=lens(z)
    assert hp>=0 and (hp>0)==won
    u=proof['native'];frames=proof['frames']
    assert (u['settled'],u['won'],u['tape'])==(hp,won,tape)
    bind=u['proof']['binding']
    assert bind['status']=='verified'and bind['hp']==hp and bind['win']==won
    assert u['proof']['boundary']['end']==ending
    assert frames[-1]['settled']==hp and len(frames)==len(tape)+1
    for i,f in enumerate(frames[1:]):
        assert f['index']==tape[i]and frames[i]['detail'][tape[i]]==bind['actions'][i],('index',i)
    if 'control'in z:
        c=z['control']
        assert tuple(c[k]for k in ('drink','discard','paid'))==tuple(u[k]for k in ('drink','discard','paid'))
        if 'binding'in c['proof']:assert c['proof']['binding']['actions']==bind['actions']
        return Counter()
    s=z['result']['world']['settled'][0]
    assert s['actions']==[[i,v,bind['actions'][i]]for i,v in enumerate(tape)]
    assert s['potions']==bind['potions']
    return audit.routes(z,frames,reason)
def cold(p,e,b,z):
    start=tick()
    t,h,v,_=lens(z);u=dict(tape=t,won=v,settled=h)
    p.independent(e,u)
    frames=p.probe(**pv.hdr(b),init=True,actions=t)
    return dict(native=u,frames=frames,elapsed=tick()-start)
def read_set(spec):
    out=[]
    for fragment in spec.split('+'):
        label,arms=fragment.split('/')
        out.extend((label,m)for m in arms.split(','))
    assert len(set(m for a,m in out))==len(out)
    return out
def run(folder,group,spec,reverse='',n='0',part='0',parts='1',start='0',rule=audit.early):
    setup();guard(True)
    label=folder+'_'+str(part)+'_'+str(start)
    todo=read_set(spec)
    cases=panel(group)[int(start):]
    if int(n):cases=cases[:int(n)]
    cases=cases[int(part)::int(parts)]
    tally=Counter();summary=[]
    when=tick()
    pulse('verify'+label,True)
    with closing(pv.Verify())as p:
        print(folder,'ready',len(cases),flush=True)
        for i,(r,b)in enumerate(cases):
            id=r['id'];seen={};e=entry(r,p.probe)
            assert e['prefix']==b
            for origin,arm in todo:
                try:
                    z=get(W/origin/arm/(id+'.gz'))
                    assert z['case']==r and z['b']==b and z['mode']==arm and not z.get('offline')
                    sign=None
                    if reverse:
                        z2=get(W/reverse/arm/(id+'.gz'))
                        first,second=semantic(z),semantic(z2)
                        assert first==second,compare.delta(first,second)
                        sign=sig(first)
                    k=tuple(lens(z)[0])
                    if k not in seen:
                        proof=cold(p,e,b,z)
                        seen[k]=(arm,proof);tally['unique']+=1
                        log(W/folder/arm/(id+'.gz'),proof)
                    share,proof=seen[k]
                    t=validate_native(z,proof,rule)
                    if reverse:assert t==validate_native(z2,proof,rule)
                    u=proof['native']
                    summary.append(dict(id=id,origin=origin,mode=arm,proof=share,digest=sign,
                        drink=u['drink'],discard=u['discard'],paid=u['paid'],hp=u['settled'],n=len(k),metrics=t))
                    tally.update(t);tally.update(moves=len(k),fights=1)
                except Exception as exc:
                    log(H/'failures'/(label+'.json'),dict(id=id,mode=arm,error=str(exc)[:300],group=group))
                    print('failure',id,arm,flush=True)
                    raise
            pulse('verified'+label)
            if i%10==0:print(i,id,tally['unique'],flush=True)
    log(H/'jobs'/(label+'.json'),dict(results=summary,tally=tally,elapsed=tick()-when,clock=pulse('proof'+label),sources=spec,reverse=reverse,procs=p.c.lab.proc_events))
    print(tally['fights'],tally['unique'],tally['roots'],(tick()-when)/1e9)
if __name__=='__main__':run(*sys.argv[1:])
