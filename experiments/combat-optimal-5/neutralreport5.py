"""Use every legal offering. Compare the 31-card partial neutral dictionary,
restricted compositions and a relaxation giving zero cost to all unsupported
choices. All policies must commit one choice before learning the second menu."""
from cross5 import *
from evidence5 import norm,combine
F=w.F
S=a.SKIP
def gather(use):
    root=read(J/'reach/crosswhite/plan.json')
    assert root['snap']==hashfile(HOME/'cross5.py')
    activate()
    old=list(csv.DictReader((DOC/'CASCADE-MENU.csv').open('r',encoding='utf8')))
    table={(v['attack'],v['white']):v for v in old}
    assert len(table)==34*19
    extra=[(S,n) for n in EXTRA]+[tuple(x)for x in root['jobs']]
    changes=[]
    for atk,c in extra+[(v['attack'],v['white'])for v in old if v['proof']!='equal']:
        new=c in neutrals or c=='Anointed'
        if new:domains=['nwhite'if atk==S else 'crosswhite']
        else:
            domains=['completepairs','relief']
            a.A0=set(a.menu0(a.AP));a.C0=set(WHITE)
        k=w.name(atk,c);arr=[]
        f=w.context(atk,c)
        for d in domains:
            for p in sorted((J/'reach'/d/k).glob('*/result.json')):
                r=norm(p);assert r['root']==sha(raw(f))
                if r['signature']:assert hashfile(p.parent/read(p)['file'])==r['signature']
                arr.append(r)
        if not new and not arr:continue
        b=combine(arr)
        if not new:
            z=table[atk,c]
            assert F(b['lower']or 0)>=F(z['lower']or 0)
            if z['upper']:assert F(b['upper'])<=F(z['upper'])
        changes.append(dict(attack=atk,white=c,**b))
        table[atk,c]=changes[-1]
    print(len(table),Counter(v['proof']for v in changes),now(),flush=True)
    if use:sheet('NEUTRAL',changes)
    return {(atk,c):(F(v['lower']or 0),F(v['upper'])if v['upper']else None)for (atk,c),v in table.items()}
def fold(data,order,side,extend):
    kind=lambda v:a.AP if v=='A'else a.CP
    first,second=map(kind,order)
    rows={};v={}
    for p in [S,*sorted(a.menu0(first))]:
        options={}
        for q in [S,*sorted(a.menu0(second))]:
            k=(p,q)if order=='AC'else(q,p)
            if k in data:options[q]=data[k][side]
            elif extend and side==0:options[q]=F(0)
        if options:
            assert S in options
            v[p],hist=w.expectation(second,options)
            rows[p]=dict(value=str(v[p]),menu=hist)
    result,counts=w.expectation(first,v)
    assert sum(counts.values())==len(w.triples(first))
    return result,dict(value=str(result),first=counts,conditional=rows)
def summary(pub):
    d=gather(pub);items=[];detail=[]
    for mode in ('single-or-18','crosses','unrestricted-open'):
        for order in ('AC','CA'):
            part={k:v for k,v in d.items()if mode!='single-or-18'or S in k or k[1]in WHITE}
            (l,x),(u,y)=[fold(part,order,j,mode=='unrestricted-open')for j in (0,1)]
            assert u is not None and l<=u
            r=dict(mode=mode,order=order,choices=len(part),menus=5456*20825,lower=str(l),upper=str(u),lo=float(l),hi=float(u),closed=int(l==u))
            items.append(r);detail.append(dict(mode=mode,order=order,lower=x,upper=y))
            print(r,now(),flush=True)
    if pub:sheet('ORDER',items);publish('ORDER-PROOF.json',detail)
if __name__=='__main__':summary(sys.argv[1]=='publish')
