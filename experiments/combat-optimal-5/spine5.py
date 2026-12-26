"""Contrast monotone hit counts on unarmored targets with damage reflection.
Independent predeal measurements on the same controlled HP. Native tests stay
at the actual initial 99 gold. Other amounts are conditional calculations."""
from threshold5 import *
D=J/'coinspine'
def prepare():
    setup()
    base=next(e for e in read(J/'grid/plan.json')['rows']if e['group']=='duo'and e['mechanism']=='Base')
    cases=[]
    for tag,extra in [('Base',[]),('MyShinies',[['MyShinies',0]]),('MyShinies+',[['MyShinies',1]])]:
        control=dict(enc='TOADPOLES_WEAK',add=extra)
        cases.append(dict(k='SPINE-'+tag,inp=dict(seed=seed(base['s'],0,0),init=True,control=control)))
    store(st.T/'SPINE.json',dict(rows=cases,src=hashfile(HOME/'spine5.py')))
    st.setup=lambda x:(Gold,'coinB',[])
    st.live('SPINE')
def frame(hits):
    name='SPINE-'+('Base'if not hits else 'MyShinies+'if hits==9 else 'MyShinies')
    z=read(st.T/f'paths/{name}.gz');f=z['frame']
    assert f['board']['gold']==99 and Gold(f).enemy==105
    if hits not in (0,4,9):f=dict(f,board=dict(f['board'],gold=20*hits))
    return f,z
def job(hits):
    setup()
    f,z=frame(hits)
    for t in (2,6,8,10,12):
        if left()<1950:return
        if reach5.width5(Gold(f),t,1)not in (8,16):break
        q=reach5.layer('spines-'+str(hits),f,1,t,'spines',18000000,'spines','coinB',1120000)
        if q['status']not in ('lower','interval','feasible')or q['solve']['nodes']>12000000:break
def report():
    setup()
    rows=[];steps=[]
    for d in sorted((J/'reach/spines').glob('spines-*'),key=lambda p:int(p.name.split('-')[1])):
        hits=int(d.name.split('-')[1]);f,z=frame(hits)
        assert z['hp']==frame(0)[1]['hp']
        arr=[]
        for p in sorted(d.glob('*/result.json')):
            u=evidence5.norm(p)
            assert u['root']==sha(raw(f))and u['open']==1
            if u['signature']:assert hashfile(p.parent/read(p)['file'])==u['signature']
            arr.append(u);steps.append(u)
        b=evidence5.combine(arr);ref=hits in [0,4,9]
        rows.append(dict(hits=hits,hp='/'.join(map(str,z['hp'])),gold=f['board']['gold'],actual=z['loss']if ref else '',dead=z['path']['dead']if ref else '',**b))
        print(hits,b['proof'],b['lower_value'],b['upper_value'])
    sheet('SPINES',rows);sheet('SPINES-LAYERS',steps)
if __name__=='__main__':
    if sys.argv[1]=='plan':prepare()
    if sys.argv[1]=='go':job(int(sys.argv[2]))
    if sys.argv[1]=='report':report()
