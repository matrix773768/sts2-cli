"""Controlled witnesses and training selection. Results are projected endpoints only."""
from latent_rules import *
import tabletop as bridge
from aliases import profile
def catalog():
    raw0=bridge.call(0,'catalog',[])
    assert raw0==bridge.call(1,'catalog',[])
    required=set(TRAIN_NAMES+NEW+PROBE+CHECK+[n.rstrip('+') for n,s in READ])
    info={}
    static=js(D/'turn/deck.json')
    for a in raw0:
        if a['id'] not in required:continue
        for k,c in enumerate(a['forms']):
            name=a['id']+'+'*k
            assert c['actual']==a['id']and c['up']==bool(k)
            times=int(c['attack']>0)
            if name in static:times=static[name][-1]
            if name=='Peck':times=3
            info[name]=[a['idx']*2+k,c['cost'],c['attack'],c['block'],int(c['exhaust']),c['kind'],times]
    assert set(keys(sorted(required)))==set(info)
    put(F/'actions.json',info)
    return info
def pool(tag,deck,names,ids,seed):
    cases=[]
    for name in keys(names):
        cmds=[];z=[]
        for j in ids:
            u,s=READ[j]
            a=[deck[name],deck[u]]
            x=[6,80,24,3,s,1,0,0,0]
            serial=seed+100*len(cases)+j
            cmds.append(bridge.cmd(serial,a,x))
            z.append([u,j])
        k=tag+'-'+str(len(cases))
        raw0=profile(k,cmds,'tree')
        seen={};missing=[]
        if raw0 is None:missing=list(range(len(cmds)))
        else:
            for (u,j),tree in zip(z,raw0):
                states={r[0]:r for r in tree}
                if 12 not in states:
                    missing.append(j);continue
                x1=states[1];x2=states[12];initial=states[0]
                delta=[x1[m]-initial[m]for m in [6,7]]
                a=deck[u]
                harm=x1[4]+x1[5]-x2[4]-x2[5]
                blk=x2[2]-x1[2]-(a[3]+x1[7]if a[3]else 0)
                seen[str(j)]=dict(q=[a[2],x1[6],a[6],harm,blk],delta=delta,cost=initial[3]-x1[3])
        cases.append(dict(name=name,file=k,seen=seen,missing=missing))
        safety()
    return cases
def learn(deck):
    old=pool('source',deck,TRAIN_NAMES,range(len(READ)),11110400)
    assert all(not c['missing']for c in old)
    prior=[];info=[]
    for c in old:
        choice,bad,equiv=select([v['q']for v in c['seen'].values()])
        info.append(dict(name=c['name'],selected=choice,rule=str(LIB[choice]),bad=bad,aliases=len(equiv),all=str(equiv)))
        prior.append(choice)
    table('latent-old',info);put(F/'source.gz',old)
    order=ask_order(deck,prior)
    print('transferable',Counter(LIB[t]for t in prior),'order',order)
    put(F/'classes.json',dict(prior=prior,order=order,read=READ,code=fh('latent_rules.py')))
    return prior,order
def persistence(deck,prior):
    anchors=['StrikeIronclad','DefendIronclad','TwinStrike']
    source=[]
    for i,name in enumerate(keys(TRAIN_NAMES)):
        x=[7,80,32,4,2,1,0,0,0]
        hand=[deck[n]for n in [name]+anchors]
        command=bridge.cmd(11130400+i,hand,x)
        tree=profile('duration-'+str(i),[command],'tree')[0]
        states={str(r[0]):r for r in tree}
        u=states['1']
        effects=[u[j]-states['0'][j]for j in [6,7]]
        horizon=[]
        for k in (1,2):
            pred=alternatives(x,hand,15,0,(prior[i],k,effects))
            err=sum([list(pred[a][1])!=bridge.readings(states[a])[:6]for a in ['1','12','123','1234']])
            horizon.append(err)
        source.append(dict(name=name,rule=prior[i],once=horizon[0],turn=horizon[1]))
    table('latent-duration',source)
    return 1+int(sum(v['turn'] for v in source)<sum(v['once']for v in source))
def start():
    d=catalog();prior,order=learn(d)
    t=persistence(d,prior)
    print('repeat',t)
    put(F/'support-lock.json',dict(classes=fh(F/'classes.json'),domain=dict(new=NEW,legacy=PROBE),duration=t,policy=order,start=now()))
    examples=pool('test',d,NEW+PROBE,order,11200400)
    for c in examples:
        if c['missing']:print('missing',c['name'],c['missing'])
    put(F/'witness.gz',examples)
if __name__=='__main__':
    with job('latent-teach'):start()
