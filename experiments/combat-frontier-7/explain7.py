"""After the lock, inspect an unchanged final shortlist. This is neither a rerun
nor a deployment. We reuse existing quotations only. No feedback into the policy."""
from recount7 import get,H,W,D,Counter,CELLS
from scores7 import table
def quote(stage):
    return dict(zip(stage['job']['indices'],stage['values'],strict=True))
def argmax(v,prior,margin):
    if prior not in v or 0 not in v:return prior
    top=max(sorted(v),key=lambda i:round(v[i],5))
    if round(v[top]-v[0],5)<=margin:return 0
    return prior if top!=prior and v[top]<v[prior]+.35 else top
def ablate(l):
    q=l['f6'];z=q['result7']
    layers=list(map(quote,z['steps']))
    old=z['base'];new=z['pick']
    assert len(layers)==4 and z['reason']=='contest'
    valid=[j for j in z['focus']if all(d.get(j)is not None for d in layers)]
    def price(weights,margin=.3):
        values={j:sum(w*t[j]for t,w in zip(layers,weights))/sum(weights)for j in valid}
        return argmax(values,old,margin)
    v=[.15,.25,.30,.30]
    original=argmax({i:x for i,x in enumerate(z['values'])if x is not None},old,.3)
    assert original==new
    # The lowered margin with just the provisional evidence is assessed on the
    # original finalists, not on an enlarged menu.
    compare=dict(raiseMargin=price(v,1.),onlyFirst=price([.4,.6,0,0]))
    for n,label in enumerate(('withoutC','withoutR','withoutR14','withoutThird')):
        w=v.copy();w[n]=0
        compare[label]=price(w)
    enabled={k:int(c!=new)for k,c in compare.items()}
    enabled.update(dict(switched=int(new!=old),revert=int(old!=0 and new==0),new=int(new!=0 and old!=new),
        agreement=int(new==z['initial']),strong=int(new!=old and new and z['values'][new]-z['values'][0]>1),
        forecast=int(bool(z['windows'])),small=int(sum(x is not None for x in z['prior'])<=3),
        rescoreDisagrees=int(new!=price(v))))
    return enabled
def paired(a,b):
    x,y=a['search_log'],b['search_log']
    roots=Counter()
    for i,(l,r)in enumerate(zip(x,y)):
        u,v=l['f6'],r['f6'];p,q=u.get('result7',{}),v.get('result7',{})
        assert l['step']==r['step']
        assert u.get('offer',{}).get('words')==v.get('offer',{}).get('words')
        assert p.get('steps',[])[:2]==q.get('steps',[])[:2]
        roots.update(shared=1)
        if len(p.get('steps',[]))>=2 and 'base'in p:
            assert p['base']==q.get('base',q['pick'])
            roots['available']+=1
            sa,sb=p['steps'][2:],q['steps'][2:]
            if bool(sa)!=bool(sb):roots['gateDifference']+=1
            if sa and sb:
                if set(p['focus'])!=set(q['focus']):roots['setDifference']+=1
                if sum(x is not None for x in p['prior'])>3:roots['weighted']+=1
                if p['steps'][2:]!=q['steps'][2:]:roots['differentEvidence']+=1
        if u['commit']==v['commit']:continue
        roots['first']+=1
        roots['firstByGate'if bool(p['steps'][2:])!=bool(q['steps'][2:])else'firstByPrice']+=1
        if u['commit'][0]!=v['commit'][0]:roots['differentFirstAction']+=1
        if a['tape']==b['tape']:roots['sameTape']+=1
        return roots
    assert a['tape']==b['tape']
    return roots
def main():
    plan=get(D/'FROZEN.json')['plan'];z=plan['rounds'][0]
    agg={};evidence={}
    for i,(r,b)in enumerate(get(H/'locked.gz')):
        def load(m):return get(W/z/m/(r['id']+'.gz'))['result']['world']
        a=load('Plan');scope='hard'if r['cell']in CELLS else'other'
        for m in ('Fast','Uniform','Gap','Blind','More'):
            other=load(m);shared=paired(a,other)
            shared['gain']=a['settled'][0]['hp']-other['settled'][0]['hp']
            shared['pairs']=1
            for key in (scope,r['cell'],'all'):evidence.setdefault((m,key),Counter()).update(shared)
        for l in a['search_log']:
            p=l['f6'].get('result7',{})
            if p.get('reason')!='contest':continue
            vals=ablate(l)
            for kind in ['all','changes'if vals['switched']else'kept']:
                for key in (scope,r['cell'],'all'):
                    agg.setdefault((key,kind),Counter()).update(dict(vals,n=1))
        if i%70==0:print(i,flush=True)
    table('DIRECTION',[dict(cell=cell,group=kind,**c)for (cell,kind),c in agg.items()])
    cols=list(dict.fromkeys(k for v in evidence.values()for k in v))
    table('TOGETHER',[dict(baseline=m,cell=cell,**{k:c.get(k,0)for k in cols})for (m,cell),c in evidence.items()])
    print(agg['hard','changes'],evidence['Uniform','hard'])
if __name__=='__main__':main()
