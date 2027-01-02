"""Isolated retrospective A checks. Native hand and provenance never leave this process."""
from base13 import *
import deal13 as dl, numpy as np, itertools
import cache13 as cache,library2
def exact():
    # An independent reference enumerates ordered *physical* permutations.
    r=np.random.default_rng(385);counts=Counter()
    template=next(cache.batches('pilot'))[-2]
    log=[]
    for kind,hh,tt,bb,mid,disc,mods in [
         ('normal',0,0,0,7,0,[]),('copies',0,0,0,6,0,[]),('top_bottom',0,1,1,3,4,[]),
         ('pinned',0,2,1,5,2,[]),('retained',2,0,0,3,5,[]),('no_draw',0,0,0,4,1,[['MindRot',5]]),
         ('refill',0,1,1,1,6,[]),('extra',1,1,0,4,4,[]),('blocked',0,0,0,6,1,[['Mayhem',1]]),
         ('empty',0,0,0,0,0,[]),('reduced',1,1,0,5,3,[['MindRot',2]]),('full',9,0,0,5,3,[])]:
        def instance(j):return dict(template['discard'][0],kind='A'+str(j if kind!='copies'else j//2),enchantments=[])
        b=dict(template,hand=[instance(j+50)for j in range(hh)],turn=3 if kind=='extra'else 2,round=2,
            top=[instance(j+20)for j in range(tt)],bottom=[instance(j+30)for j in range(bb)],
            bag=[[instance(j),1]for j in range(mid)],discard=[instance(40+j)for j in range(disc)],
            exhaust=[],play=[],powers=mods,relics=[],terminal=None,choice=None)
        cards,Z,law=dl.single(b);s,f,p,m=law
        if kind=='blocked':assert s!='ok';log.append([kind,s]);continue
        assert s=='ok'
        norm=lambda hand:tuple(sorted(cards[int(j)]['kind']for j in hand))
        base=Counter();goal=Counter()
        hand,top,bottom,bag,dis,_,_=Z
        n=min(10-hh,0 if kind=='no_draw'else (3 if kind=='reduced'else 5))
        for x in itertools.permutations(bag):
            for y in itertools.permutations(dis if tt+bb+mid<n else []):
                base[norm(hand+(top+list(x)+bottom+list(y))[:n])]+=1
        for group,v in dl.enumerate_law(law):goal[norm(group)]+=v
        assert set(base)==set(goal) and max(abs(goal[k]-v/sum(base.values())) for k,v in base.items())<1e-10
        fx=np.zeros((1,10),np.int32);fx[0,:len(f)]=np.array(f)+1
        pop=np.zeros((1,10),np.int32);pop[0,:len(p)]=np.array(p)+1
        args=[np.repeat(z,2048,0)for z in [fx,pop,np.array([len(p)]),np.array([m])]]
        sampled=dl.deal(*args,r,16).reshape(-1,10)
        assert all(len(set(line[line>0]))==len(line[line>0])for line in sampled[:128])
        obs=Counter(norm(x[x>0]-1)for x in sampled)
        err=max(abs(v-obs[k]/len(sampled))for k,v in goal.items())
        assert err<.018 and set(obs)==set(base)
        log.append([kind,len(base),err])
    return log
def inspect(tag='drawA'):
    import hand2
    from sources2 import Inputs
    a=stage('design')
    print('exact',ex:=exact(),flush=True)
    db=library2.Dataset();counter=Counter();examples={};out=[];hard=Counter()
    routes={};stamp_file=read(hand2.BUILD/'lock.json')
    assert stamp_file['sha']==digest(hand2.EXE)
    with closing(hand2.Pipe(hand2.EXE))as native:
        for c,u,k,i,b,_ in cache.batches('pilot'):
            assert group(u)=='train'
            cards,z,(why,f,p,n)=dl.single(b)
            cards=[dl.arrival(x,dict(b['powers'])) for x in cards]
            folder=db.bykey[k][0]
            if why!='ok':counter['disabled']+=1
            labels=['real']if why=='ok'else ['unsupported']
            for j,v in (('retained',z[0]),('top',z[1]),('bottom',z[2]),('shuffle',set(z[4])&set(f+p)),
                ('repeated',len(set(raw(x)for x in cards))<len(cards)),('offset',b['turn']!=b['round'])):
                if v:labels.append(j)
            # Re-execute a stratified diagnostic subset before checking stored arrivals.
            todo=[g for g in labels if hard[g]<6]
            v=db.battle(k)
            q=v['cuts'][i];assert q['state']==b
            if q['extra'] and hard['extra']<4:todo.append('extra')
            if todo:
                run=folder.name[1:].rsplit('_',1)[0];name=read(D/'runs'/run/'open.json')['spec']['source']
                if name not in routes:routes[name]=Inputs(name+'.json')
                src=routes[name];slots=read(folder/'receipt.gz')['assigned']
                t=next(src[j]for j,_ in slots if src[j]['id']==v['parent']['id'])
                assert t['occurrence']==v['entry']
                rsp=native(seed=t['seed'],prefix=t['prefix'],actions=v['actions'])
                hand2.check(v,rsp);hard.update(todo)
                out.append([k,i,todo,sig(rsp)])
            if why!='ok':continue
            counter['supported']+=1
            if q['d'] is None:
                counter['direct']+=1;examples.setdefault('direct',[k,i]);continue
            if q['kind']!='play':
                counter['pending']+=1;examples.setdefault('pending',[k,i]);continue
            hand=v['states'][q['d']][0]['hand']
            # Frequency support check, no conditioning or sample removal based on observed cards.
            for label,convert in [('type',lambda x:(x['kind'],x['level'])),('full',raw)]:
                a0=Counter(convert(cards[j])for j in f)
                a1=Counter(convert(cards[j])for j in p)
                observed=Counter(map(convert,hand))
                if len(hand)!=n+len(f) or not a0<=observed<=a0+a1:
                    counter[label+'_miss']+=1
                    examples.setdefault(label+'_miss',[k,i,len(f),n,len(hand)])
                else:counter[label+'_ok']+=1
    print(counter,hard,examples,flush=True)
    freeze(tag,exact=ex,native=out,counts=counter,coverage=hard,first=examples,sampler=digest(E/'deal13.py'))
def differences():
    """Aggregated semantic audit only. Never pass actual draws or outcomes to a learner."""
    db=library2.Dataset();delta=Counter();classes=Counter();changes=Counter()
    for _,_,k,i,b,_ in cache.batches('pilot'):
        cards,_,(why,f,p,n)=dl.single(b)
        if why!='ok':continue
        v=db.battle(k);q=v['cuts'][i]
        if q['d'] is None:continue
        hand=v['states'][q['d']][0]['hand']
        cand=[cards[j]for j in f+p]
        for x in hand:
            close=[z for z in cand if (x['kind'],x['level'])==(z['kind'],z['level'])]
            if x in close:cand.remove(x);continue
            if not close:delta['unmatched']+=1;continue
            z=min(close,key=lambda z:sum(x[t]!=z[t]for t in x));cand.remove(z)
            fields=[t for t in x if z[t]!=x[t]]
            delta['/'.join(fields)]+=1
            classes[x['kind']]+=1
            for t in fields:changes[str([t,z[t],x[t]])]+=1
    print(delta,classes.most_common(10),changes.most_common(8))
    freeze('semantics',fields=delta,categories=classes,changes=changes)
