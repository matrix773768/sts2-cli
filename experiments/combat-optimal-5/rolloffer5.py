"""Rerank by up to two layers of exact damage. Measure the value of
receding search only after the untouched reader has repriced every edge."""
from complete5 import *
import complete5 as prior,inspect
D=J/'rolloffer'
def run2(j,n):
    src=inspect.getsource(prior.run).replace("'up16'","'roll16'").replace("HOME/'complete5.py'","HOME/'rolloffer5.py'")
    src=src.replace("3750","2580").replace("7700000000","9650000000").replace('27500000,960000','23100000,1060000')
    src=src.replace('    for v in jobs[j::n]:','''    rows=list(csv.DictReader((DOC/'FULL33.csv').open()))
    weights=read(DOC/'FULL33-PROOF.json')['choices'][1]
    priority={q['card']:float(F(q['upper'])-F(q['lower']))*weights.get(q['card'],0)for q in rows}
    jobs.sort(key=lambda q:-priority[q['key'].split('-',1)[1]])
    for v in jobs[j::n]:
        if (C/v['key']/'summary.json').exists() or not priority[v['key'].split('-',1)[1]]:continue''')
    env=vars(prior).copy();env['C']=D
    exec(src,env);env['run'](j,n)
def report2():
    rows=list(csv.DictReader((DOC/'FULL33.csv').open()))
    out=[]
    for z in rows:
        p=D/('30178-'+z['card'])/'summary.json'
        r=dict(card=z['card'],lower=z['lower'],before=z['upper'],upper=z['upper'],status='',tested='',ms='',keys='',improved=0)
        if p.exists():
            q=read(p);u=q.get('upper')
            assert q['root']==sha(raw(item(q['key'])[0]))and r['lower']==q['lo']
            r.update(tested=u or '',status=q['boolean'].get('stop','verified'if u else 'no'),ms=q['cpu']/1e6,keys=q['boolean'].get('proof'))
            if u:
                assert hashfile(p.parent/'choice.txt')==q['policy']and u==q['audit']['value']and F(u)>=F(r['lower'])
                if F(u)<F(z['upper']):r.update(upper=u,improved=1)
        out.append(r)
    (lo,x),(hi,y)=[expectation('AttackPotion',{q['card']:F(q[k])for q in out})for k in ['lower','upper']]
    q=dict(k=30178,lower=str(lo),upper=str(hi),lo=float(lo),hi=float(hi),choices=[x,y],exact=sum(z['lower']==z['upper']for z in out))
    print(q['lo'],q['hi'],q['exact'],Counter(v['status']for v in out),sum(v['improved']for v in out),now())
    sheet('ROLL33',out);publish('ROLL33-PROOF.json',q)
if __name__=='__main__':
    if sys.argv[1]=='go':run2(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':report2()
