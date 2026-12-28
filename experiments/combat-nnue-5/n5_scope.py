"""Account for all acquired worlds, gaps by act, and label eligibility.
Secondary encounter-mechanism tabulation is descriptive only."""
from n5_support5 import *
from n5_stats5 import *
def offers():
    reg=get('native-registry.gz')['rows']
    data=[];flow=[];errors=[];seen=set()
    for start,end in [(0,48),(48,480),(1008,1168),(1168,1280)]:
        name=reg[start]['role'];frames=[]
        for i in range(start,end):
            v=reg[i];assert v['role']==name
            a=get(f'arrival/arrive/{i}.gz')
            assert a['seed']==v['seed'] and v['master']not in seen
            seen.add(v['master'])
            if a['status']!='RunOver':errors.append(dict(split=name,i=i,last=a['end'][0],status=a['status']))
            for j,(off,act,e,hp,mx,*extra)in enumerate(a['fights']):
                if not e:continue
                frames.append(dict(i=i,act=act,root=j,room=e[1],enc=e[0],hp=hp,max=mx))
        for act in (1,2,3):
            z=[r for r in frames if r['act']==act]
            c=Counter(r['room']for r in z)
            flow.append(dict(split=name,act=act,plan=end-start,worlds=len({r['i']for r in z}),fights=len(z),
                unique=len({r['enc']for r in z}),**c))
    table('REACH.csv',flow);table('ARRIVAL-ERROR.csv',errors)
    prior=get('origin.json')['worlds']
    assert not seen&{z[1]for z in prior}
def audit_labels():
    names=['maths','nat2','math-transfer','native-transfer','math-review','native-review']
    counter=defaultdict(Counter);train=defaultdict(set)
    obs={};features=defaultdict(Counter)
    math=data5()
    stats=get('quotes/summary.gz')['stats']
    unseen=set()
    for name in names:
        role='fit'if name in ('maths','nat2')else name.split('-')[1]
        frames={}
        world=defaultdict(set);all_keys=defaultdict(set)
        for part in get('data/'+name+'/parts.json')['parts']:
            m,(l,x,y,t)=chunk(part);a=0
            for act,w,i,k,room,size,z in m:
                if act:
                    if i not in frames:
                        q=get(f'livefit/{i}.gz'if role=='fit'else f'{role}/reveal/{i}.gz')
                        frames[i]=(q['request'],q['response']['rows'])
                        assert q['request']['seed']==w
                    req,resp=frames[i]
                    point=req['points'][k];p=resp[k];enc=point['enc']
                    assert len(p['rows'])==len(z) and point['act']==act
                    j=point['j'];turn=point['off']
                else:
                    row=math[i] if role=='fit'else (get(role+'/selection.gz')['normal']+get(role+'/selection.gz')['weak'])[i]
                    assert row['seed']==w and (role!='fit'or row['split']==0)
                    enc=row['enc'];j=i;turn=k
                group=role,act
                world[group].add(w);all_keys[group].add((w,j))
                c=counter[group];c['roots']+=1;c[room]+=1
                c['menu']+=size;c['sampled']+=len(z)
                for r,(idx,cost,g,end,death,u,h,pi)in enumerate(z):
                    assert 0<pi<=1 and 0<=cost and min(u)>=0 and (not end or max(u)==0)
                    if act:
                        v=p['rows'][r]
                        assert sum(max(b-d,0)for b,d in v['paid'])==cost and v['path']
                        assert [(y-cost,int(lost)) for y,lost,_,_ in v['y']]==list(zip(u,h))
                        assert all(cost<=fee<=y for y,lost,fee,_ in v['y'])
                        assert bool(end)==(v['kind']in ('dead','win')) and bool(death)==(v['kind']=='dead')
                        c['event_'+v['kind']]+=1
                        if v['kind']=='draw'and v['mem']['owed']<0:c['unknown_due']+=1
                    c['terminal'if end else'nonterminal']+=1
                    if cost>0:c['charged']+=1
                    c['tickets']+=len(u);c['deaths']+=sum(h)
                    if pi<1:c['sampled_tail']+=1
                    if not end:
                        f=int(t[a,0]);st=bits(f)
                        if role=='fit':
                            train['enc'].add(enc)
                            for bit in st:
                                train['flags'].add(bit);train[enc].add(bit)
                        else:
                            # Require each marginal seen in fitting data, interaction unobserved.
                            if enc in train['enc'] and any(bit in train['flags'] and bit not in train[enc]for bit in st):
                                unseen.add((role,act,w,i,k))
                        for bit in st:features[group][NAMES[bit]]+=1
                    a+=1
            assert a==len(l)
            frames.clear()
        for g in world:counter[g].update(worlds=len(world[g]),entries=len(all_keys[g]))
    rows=[dict(split=a,act=b,**v)for (a,b),v in counter.items()]
    table('LABELS.csv',rows)
    table('FLAGS.csv',[dict(split=a,act=b,**v)for (a,b),v in features.items()])
    save('coverage.gz',dict(names=sorted(train['enc']),interactions=sorted(unseen)))
    extra=[]
    for a in range(4):
        z=[r for r in stats if r['act']==a and (r['split'],a,r['world'],r['pos'],r['j']) in unseen]
        for (arm,),b in groups(z,'model').items():
            extra.append(dict(act=a,model=arm,**ids(b),**stat(b,'regret','hit1','safer','severe')))
    if extra:table('ENCOUNTER.csv',extra)
    for r in rows:print(r['split'],r['act'],r['roots'],r['nonterminal'],r['tickets'])
    print('posthoc',len(unseen))
if __name__=='__main__':offers();audit_labels()
