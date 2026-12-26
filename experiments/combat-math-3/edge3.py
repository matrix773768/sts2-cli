from valid3 import *
def lethal(p,u,dev):
    for v in dev:
        inp=case(v,0,['Bloodletting'])
        f,=p(**inp);g=assemble(f);path=[]
        for turn in range(6):
            if turn in (1,2,3):
                if 5 not in check.menu(g,f):break
                f,=p(actions=[check.menu(g,f)[5]]);path.append(5)
            f,=p(actions=[check.menu(g,f)[0]]);path.append(6)
        else:
            m=check.menu(g,f)
            assert f['board']['hp']==3
            if 14 not in [encode(g,a)for a in m]:continue
            x=witness(p,u,inp,path+[14]);assert x['settled']==0 and x['log'][-1]['paid']==3
            q=u.plan(x['log'][-1]['z'],g.mask,2,3,120000,2,True);assert 14 not in q['path']
            x.update(avoid=q);return x
    raise ValueError('death')
def shuffle(p,u,dev):
    for v in dev:
        inp=case(v,0,['Bloodletting','RageCard','Inflame','ShrugItOff'])
        f,=p(**inp);g=assemble(f)
        hand=lambda:{encode(g,a):k for a,k in check.menu(g,f).items()}
        path=[]
        for t in range(2):
            if 15 in hand():
                f,=p(actions=[hand()[15]]);path.append(15)
            f,=p(actions=[hand()[6]]);path.append(6)
        if 13 in hand()and 15 in path:
            x=witness(p,u,inp,path+[13,6])
            assert not sum(x['log'][-2]['z'][2]) and x['log'][-2]['next'][2][7]==x['log'][-2]['next'][2][9]==0
            return x
    raise ValueError('shuffle')
def direct2(p,u,dev):
    for name,fn in [('death',lethal),('shuffle',shuffle)]:
        if (Z3/f'qa/{name}.gz').exists():continue
        x=fn(p,u,dev);print(name,x['inp'],x['path'],x['hp'],x['counts']);put3(f'qa/{name}.gz',x)
    # Extra M2 DEV only for this rare four-card opening. Check public hand only.
    inp=opening(p,domain('dev')[len(dev):],7,['Bloodletting','Inflame','TwinStrike'],[14,15,3,9])
    x=witness(p,u,inp,[14,15,3,9,6])
    assert x['log'][3]['next'][0][1]==x['log'][3]['z'][0][1]-20
    print('round',x['path'],x['hp']);put3('qa/round.gz',x)
def compare2(p,u):
    for j in range(6):
        name=f'bench/new{j}.gz'
        if (Z3/name).exists():continue
        base=read(Z3/f'bench/{j}.gz')
        st=base['row']['log'][0]['z'];v=base['quote'];mask=base['row']['mask']
        q=u.plan(st,mask,v['t'],64,v['work'],2,True)
        print(j,v['ns'],q['ns'],q['path'],v['v']-q['v'])
        row=witness(p,u,base['row']['inp'],q['path'])
        put3(name,dict(row=row,quote=q,delta=v['v']-q['v']))
if __name__=='__main__':
    p=Probe('g3');u=X('x2');dev=read(Z3/'open.json')['development']
    try:compare2(p,u);direct2(p,u,dev)
    finally:p.close();u.close()
