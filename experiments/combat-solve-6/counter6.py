"""Independent native witness of a precondition violation. Never run it as a supported game."""
from scope6 import *
from tests6 import playcard
def native_case(p,v):
    req=copy.deepcopy(v['inp'])
    pots=req['control'].setdefault('potions',[])
    pots.append('DropletOfPrecognition')
    f,=p(**req);tape=[];frames=[f]
    def take(j):
        nonlocal f
        tape.append(j);f,=p(actions=[j]);frames.append(f)
    # One ordinary card to discard, then Headbutt to return it.
    name=next(k for k in ['StrikeIronclad','DefendIronclad','Bash']if playcard(f,k))
    take(playcard(f,name)[0])
    if v['source']=='potion':
        take(next(i for i,d in enumerate(f['detail'])if d.startswith('DrinkPotion')and 'potion_slot: 0'in d))
        take(v['pick'])
    else:take(playcard(f,BL)[0])
    take(playcard(f,'Headbutt')[0])
    if f['board']['choice']:take(0)
    b=f['board'];assert b['top'][0]['kind']==name
    take(next(i for i,d in enumerate(f['detail'])if d.startswith('DrinkPotion')))
    c=f['board']['choice'];assert c['kind']=='AddFromDrawByType'
    ix=[i for i,o in enumerate(c['options'])if o[2]['kind']==name]
    n=len(tape)
    outcomes=[]
    for j in ix:
        nf=p(**req,actions=tape[:n]+[j])[-1]
        outcomes.append([j,[o['kind']for o in nf['board']['top']],sha(raw(nf))])
    print(v['source'],name,tape,outcomes)
    return dict(inp=req,tape=tape,frames=frames,outcomes=outcomes)
if __name__=='__main__':
    locked();p=Probe('g3')
    try:save('counter.gz',[native_case(p,v)for v in read(Z/'lead.gz')['arms']if v['name']=='Headbutt'])
    finally:p.close()
