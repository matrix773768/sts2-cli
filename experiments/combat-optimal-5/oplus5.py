from optional5 import *
from fractions import Fraction as F
import signal5,puzzlegen5
def trials2(ver,tag,n):
    ns=optionalized()
    exec(inspect.getsource(puzzlegen5.run).replace('2310,10800','184000,196000'),ns)
    ns['run'](ver,tag,n)
def legal_scope(f,extra):
    g=Game(f);b=f['board']
    for k in ([29194,29202]+([30962]if extra else [])):
        y=real(k)
        if ids(b)!=ids(y['board']):continue
        if sorted(map(raw,y['deck']))!=sorted(map(raw,f['deck'])):continue
        if any(y['board'][key]!=b[key]for key in ['relics','potions','block','powers','energy','phase','turn','choice','top','bottom','discard','play','exhaust']):continue
        if any(v['hp']!=v['max_hp']for v in b['enemies']):continue
        project(g,g.init,b)
        return True
    return False
def free_play(ver,tag,k,domain='dev',n=12):
    ns=optionalized();handoff2=ns['handoff'];inp=prefix(k,domain)
    def once():
        lab=Probe('g3');m=Machine(ver);a=stamp(m)
        def gate(root,g,s,t,m):
            host=m.solve(g,s,1,3,2600000,250000)
            base=F(host['lo'])if 'lo'in host else None
            costs={}
            for card,detail in sorted(choose5.static_cards('AttackPotion').items()):
                game,x,pos=remap(root,g,s,detail,t)
                quote=m.solve(game,x,1,3,2600000,250000)
                costs[card]=dict(v=quote.get('lo'),stop=quote.get('stop'),nodes=quote.get('nodes'))
            covered=[F(r['v'])for r in costs.values()if r['v']is not None]
            assert len(costs)==33
            use=base is not None and len(covered)==33 and sum(covered)<33*base
            return use,dict(distribution=costs,keep=str(base),mean=str(sum(covered)/33)if len(covered)==33 else 'unknown')
        try:
            row=handoff2(lab,m,inp,rule=gate,agent=lambda g,s,m,v,j,forced:wider(g,s,m,v,j))
            b=stamp(m)
            return dict(row=row,wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2])
        finally:m.close();lab.close()
    rec=dict(rank=k,ver=ver,at=now(),checked=False,random=[])
    try:
        rec['first']=once();rec['second']=once()
        assert signal5.strip(rec['first']['row'])==signal5.strip(rec['second']['row'])
        p=Probe('g3');m=Machine(ver);rng=random.Random(47812)
        try:
            for j in range(n):
                rec['random'].append(handoff2(p,m,inp,rng,j))
        finally:p.close();m.close()
        rec['checked']=True
    except (ValueError,TypeError,AssertionError,OSError,KeyError,OverflowError,IndexError,RuntimeError):
        rec['error']=traceback.format_exc()[-1400:]
    rec['end']=now();store(f'blade/{tag}/{domain}/{k}.gz',rec)
    row=rec.get('first',{}).get('row',{})
    print(k,rec['checked'],row.get('paid'),row.get('offer'),len(rec['random']),rec.get('error',''),now(),flush=True)
def verify(ver,tag,scope,domain='dev'):
    from support5 import roots
    if domain=='transfer':
        from gate5 import locked
        assert locked()['blade']['version']==ver and locked()['blade']['extended']==int(scope)
    assert not read(J/'blade/bo2.json')['bad']
    if scope:assert not read(J/'blade/bo3.json')['bad']
    for k in roots(domain):
        f=real(k,domain)
        if not any(y['kind']=='InfernalBlade'for y in f['deck']):continue
        if ids(f['board'])not in [ids(real(q)['board'])for q in [29194,29202,30962]]:continue
        try:ok=legal_scope(f,scope)
        except (AssertionError,KeyError,IndexError,ValueError):ok=False
        if ok:free_play(ver,tag,k,domain,10 if domain=='transfer'else 12)
if __name__=='__main__':
    if sys.argv[1]=='test':trials2(*sys.argv[2:4],int(sys.argv[4]))
    if sys.argv[1]=='run':verify(*sys.argv[2:4],int(sys.argv[4]),sys.argv[5])
