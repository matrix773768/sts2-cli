"""Execute in-memory isolated computational faults. Reject by observable, not exception."""
from lab121 import *
import copy,inspect
from pathlib import Path
import reader121 as audit
import time121 as td
import pay121 as pay
from observe121 import Probe
def clone(fn,*patches,**deps):
    src=inspect.getsource(fn);s=src
    for a,b in patches:
        assert a in s
        s=s.replace(a,b)
    d=fn.__globals__.copy();d.update(deps);exec(compile(s,'<isolated '+fn.__name__+'>','exec'),d)
    changed=d[fn.__name__];changed.diff=[src,s]
    return changed
class Matrix:
    def __init__(self):self.data={}
    def check(self,name,case,correct,broken,observation,truth,field):
        clean=observation(correct);bad=observation(broken);reset=observation(correct)
        assert clean==truth and reset==truth,(name,clean,truth)
        assert bad!=truth,(name,case,clean,bad)
        src,change=broken.diff
        self.data[name]=dict(sample=case,field=field,command='python -B '+Path(sys.argv[0]).name+' '+' '.join(sys.argv[1:]),
            hashes=[sig(src),sig(change),sig(src)],observed=[clean,bad,reset],correct=src,mutant=change)
def clock():
    check=Matrix();end=check.check
    t=read(audit.V/'events/dev/w0081Boss.gz')['full'];line=td.datebook(t)
    q=dict(task='Q6',op='stock',subject='Strength',window=4,phase='D')
    def observed(fn):return fn(line,4,'Strength')['stock']
    actual=audit.applicant(t,0,q)[1]
    broken=clone(td.power,('window(line,h,phase)','window(line,1,phase)'))
    end('A2 ignore h','w0081Boss/0',td.power,broken,observed,actual,'D4 Strength')
    end('A2 C for D','w0081Boss/0',td.power,clone(td.power,('cut=window(line,h,phase)',"phase='C';cut=window(line,h,phase)")),observed,actual,'D4 Strength')
    with closing(Probe('pr4'))as pr:
        x=read(audit.V/'events/dev/w0081Boss.gz')
        z=pr(x['id'],x['tape'],trace=True)
        frame=[s['i']for s in z['trail']if s['cuts']][3]+1
        third=dict(z['trail'][frame]['b']['powers'])['Strength']
        assert third==actual
        mutant=clone(audit.applicant,('h=1 if no_h else', 'h=1 if True else'))
        end('A8 joint h',x['id'],audit.applicant,mutant,lambda f:f(t,0,q)[1],third,'raw independent D4')
        assert observed(broken)==mutant(t,0,q)[1]!=third
        fake=td.power(dict(origin={'b':{'powers':[['Vigor',7]]}}),4,'Vigor')
        assert fake['status']=='missing'
        v=read(audit.V/'events/dev/w1111Boss.gz')['full']
        held=td.wait_turn(pr,'w1111Boss',[],4)
        assert [td.power(td.datebook(held),h,'Vigor')['stock']for h in [1,2,4]]==[8]*3
        z=td.datebook(v)
        end('A2 max','w1111Boss',td.power,clone(td.power,('val=dict(v', 'val=max(prev,dict(v'),('.get(name,0)\n    changes','.get(name,0))\n    changes')),
            lambda fn:fn(z,1,'Vigor')['stock'],dict(v['trail'][5]['b']['powers']).get('Vigor',0),'retained stock')
        end('A2 expiry','w1111Boss',td.power,clone(td.power,("'consumed'if","'expired'if")),
            lambda fn:fn(z,1,'Vigor')['reason'],'consumed','spend121')
        assert any(e[0]=='spend121'for e in audit.lookup(v,0,1,'D')[1])
    local=read(audit.V/'panel/dev/w0172Weak.gz')['local']['5']
    alt=clone(td.joint,("dict(ps).get(power,0)>0","any(dict(p).get(power,0)>0 for *_,p in tab['live'])"))
    assert any(a[1]>=5 and a[2]>=1 for a in local['live']) and td.joint(local,'Strength',5,0)
    end('A2 splice','w0172Weak/5',td.joint,alt,lambda f:bool(f(local,'Strength',5,1)),False,'single path')
    t=read(audit.V/'events/dev/w0081Weak.gz')['full'];seq=td.datebook(t)
    y=td.target(seq,4,2,1)
    assert y['first']is not None
    def obs(f):
        u=f(seq,4,2,1);return [u.get('first'),u.get('amount')]
    _,ev,_=audit.lookup(t,0,4,'D')
    uid=t['trail'][0]['ids'][2];other=t['trail'][0]['ids'][1]
    j=next(i for i,e in enumerate(ev)if e[1]>0>=e[2]and e[5]==uid and not e[0].endswith('121'))
    validated=[j,sum(e[6]for e in ev[j+1:]if e[0]=='player'and e[4].endswith('#'+str(other)))]
    for name,mark,repl in [('swap','base=line','i,j=j,i;base=line'),('down B','down(e,a,identity(en[i]))','down(e,b,identity(en[j]))')]:
        end('A1 '+name,'w0081Weak/0',td.target,clone(td.target,(mark,repl)),obs,validated,'A down then B only')
    end('A1 all pressure','w0081Weak/0',td.target,clone(td.target,('amount=sum(e[6]for e in chosen)','amount=sum(e[6]for k,e in hits)')),
        lambda f:f(seq,4,2,0)['amount'],sum(e[6]for e in ev[j+1:]if e[0]=='player'and e[4].endswith('#'+str(t['trail'][0]['ids'][0]))),'other enemy pressure')
    # Compacting an enemy list may recycle a visible slot. Reuse the genuine
    # birth/departure observations, with the corpse hidden in the presentation.
    x=read(audit.V/'events/dev/w1111Elite.gz')['full']
    pre=x['trail'][0];after=next(r for r in x['trail']if len(r['ids'])>1 and any(td.living(e)for e in r['b']['enemies'][1:]))
    compact=copy.deepcopy(after);compact['ids']=compact['ids'][1:];compact['b']['enemies']=compact['b']['enemies'][1:]
    end('A1 new owner','w1111Elite',td.roster,clone(td.roster,("obs['ids']","range(2,2+len(obs['ids']))")),
        lambda f:pre['ids'][0]in f(compact),False,'native UID')
    def swap(z):
        perm=[2,1,0]
        return dict(z,b=dict(z['b'],enemies=[z['b']['enemies'][i]for i in perm]),ids=[z['ids'][i]for i in perm])
    cp=copy.deepcopy(seq);cp['origin']=swap(cp['origin']);cp['path']=[swap(x)for x in cp['path']]
    for cut in cp['marks']:
        for ph in 'CD':
            f=swap(dict(b=cut[ph],ids=cut[ph+'ids']))
            cut[ph]=f['b'];cut[ph+'ids']=f['ids']
    assert td.target(cp,4,0,1)==y
    assert td.target(seq,4,2,0)['amount']!=y['amount']
    save(audit.V/'fault/clock.gz',check.data)
    print(list(check.data))
if __name__=='__main__':clock()
