"""Two native readers, public pet counter and independent chance reconstruction."""
import hxplay as x
from hxplay import *
import helloproof
from coldframe import receipt,prior,audit
from northproof import request
def check(dst='hx-c',label='HX'):
    w=start();info=get(dst+'/plan.json');tag=info['tag'];rows=[]
    assert info['proof']==pin(executable(tag)) and info['code']==pin(HOME/'hxplay.py')
    helloproof.POS=POS;helloproof.WIDTH=WIDTH
    with service(tag)as h,observe(tag)as u,closing(Life())as pr,closing(gates8.Probe('g3'))as obs:
        for k in info['keys'].split(','):
            r=fresh()[k]
            for a in info['arms'].split(','):
                v=get(f'{dst}/{k}-{a}.gz');assert v['ok']
                tape=[t['index']for t in v['steps']]
                cmd=receipt(r,v)
                f=pr(**cmd,actions=tape,history=True);prior(f[0])
                z=obs(**cmd,actions=tape);assert z[0]==r['frame']
                for j,(one,two)in enumerate(zip(f,z,strict=True)):
                    assert two=={b:one[b]for b in two}and set(one)-set(two)<=( {'pet'} if j else {'pet','wuppy'})
                out=audit(v,v['facts'],f);g=make_x(f[0])
                assert v['initial']==json.loads(raw(dict(state=g.init,code=g.code)))
                free=generated=atoms=0;name=''
                for j,t in enumerate(v['steps']):
                    s=tuple(t['s']);m=w.compare8(g,s,u,f[j]);b=t['a']
                    assert s[171]==f[j]['pet'] and sorted(m)==t['choices'] and t['index']==m[b]
                    if s[283]:name=g.names[s[283]-1]
                    target=tuple(v['steps'][j+1]['s'])if j+1<len(tape)else None
                    free+=int(b==185)
                    if s[375]and target and not b:
                        atoms+=helloproof.law(u,g,s,t,target);generated+=1
                    else:
                        fee,_,_,d,seq=u.step(g,s,b);assert sum(n for n,x in seq)==d
                        assert fee==t['paid']+128*int(not target and not v['won'])
                        def observed(y):
                            if target:return y==target
                            hp=y[123];heal=6+12*int(2*hp<=y[124])
                            return (not hp or not any(y[l]for l in [3,4,5,60]))and (min(y[124],hp+heal)if hp else 0)==v['settled']
                        n=sum(n for n,y in seq if observed(y))
                        assert n and n*t['den']==d*t['num']
                head,_,q=request(h,v,r,k,a);assert q['decisions']==out['decisions']
                rows.append(dict(key=k,arm=a,**out,free=free,source=name,generated=generated,atoms=atoms,pet=v['facts']['wuppy'],
                    D2=head[0]['D2'],D3=head[0]['D3'],raw=q['raw'],probes=q['probes'],ms=v['whole']/1e6))
                print(k,a,out['paid'],out['commands'],generated,atoms,free,name,flush=True)
    table(label+'.csv',rows)
if __name__=='__main__':check(*sys.argv[1:])
