"""Independent rational reader, no production tree or value routine."""
from main_tree import *
from fractions import Fraction as Q
from functools import lru_cache
def graphcheck(r,label,x,reader,cache):
    assert x['D'][0][28]==0
    root=int(x['D'][0][2])
    states={i:s for i,*s in x['P']}
    nodes={n[0]:n[1:] for n in x['N']}
    actions=defaultdict(list);laws=defaultdict(dict)
    for i,j,*m in x['F']:
        assert j==len(actions[i])
        actions[i].append(m)
    parent={}
    for i,j,k,code,p,fee,*_ in x.get('O',[]):
        assert code not in laws[i,j] and p>0
        laws[i,j][code]=(k,p,fee)
        if k>=0:
            assert nodes[k][2]==code and nodes[k][0]==nodes[i][0]+1
            assert k not in parent
            parent[k]=(i,j)
    count=Counter(nodes=len(nodes));plan={};paid={};prices={};initial={};winners={}
    for i,s in states.items():
        mask=sum(1<<j for j,v in enumerate(actions[i]) if v[7]==1)
        key=(i==0,tuple(s),mask)
        if key not in cache:cache[key]=send(reader,'proof',r,*s,int(i==0),mask)
        data=cache[key]
        assert data['S'][0][0]==nodes[i][2]
        assert data['S'][0][2] and (len(data['Q'])==len(actions[i]) or (label.startswith('W') and i>0 and len(actions[i])==1))
        raw=defaultdict(lambda:defaultdict(lambda:[Q(0),Q(0)]))
        for j,code,p,q,c,won,*child in data.get('O',[]):
            branch=laws[i,j][code]
            assert (branch[0]==-1)==bool(won)
            if not won:assert states[branch[0]]==child
            raw[j][code][0]+=Q(p,q);raw[j][code][1]+=Q(p*c,q)
        for j,v in enumerate(actions[i]):
            path,length,fee,draw,turn,won,base,kind,val=v
            row=data['Q'][j]
            assert row[:7]==[j,path,length,fee,draw,turn,won] and row[7]*10**6==base
            assert kind in [0,1,3] and (kind==3)==bool(won)
            prices[i,j]=initial[i,j]=Q(base,10**9);paid[i,j]=fee
            if kind!=1:continue
            assert set(raw[j])==set(laws[i,j])
            assert sum(y[0] for y in raw[j].values())==1
            children=[]
            for code,(prob,cost) in raw[j].items():
                child,mass,toll=laws[i,j][code]
                assert abs(prob*10**12-mass)<=1 and abs(cost/prob*10**9-toll)<=1
                children.append((child,prob,cost))
            plan[i,j]=children
            count['complete']+=1;count['edges']+=len(children)
    def pick(i):
        count['ties']+=int(sum(prices[i,j]==min(prices[i,k] for k in range(len(actions[i]))) for j in range(len(actions[i])))>1)
        return min(range(len(actions[i])),key=lambda j:prices[i,j])
    for i in states:winners[i]=0 if label.startswith('W') and i else pick(i)
    def roll(i,j):
        prices[i,j]=paid[i,j]+sum(c+(p*prices[t,winners[t]] if t>=0 else 0) for t,p,c in plan[i,j])
        winners[i]=pick(i)
        if i:roll(*parent[i])
    def coincide(j,q):
        assert winners[0]==j and abs(prices[0,j]*10**9-q)<=2,(r['rank'],label,j,q,winners[0])
    def layer(s):
        coincide(s[1],s[2+s[1]])
        assert all(abs(prices[0,k]*10**9-u)<=2 for k,u in enumerate(s[2:]))
    layer(x['S'][0])
    layers={s[0]:s for s in x['S']}
    active=set()
    for i,j,win,net in x.get('U',[]):
        assert (i,j) not in active and (not i or parent[i] in active)
        active.add((i,j))
        roll(i,j);coincide(win,net)
        if len(active)==x['D'][0][24]:layer(layers[1])
        count['increments']+=1
    assert active==set(plan)
    for i,win,net in x.get('J',[]):
        winners[i]=pick(i);roll(*parent[i]);coincide(win,net)
        count['increments']+=1
    layer(x['S'][-1])
    assert root==winners[0]
    for i,a in actions.items():
        assert nodes[i][1]==winners[i]
        for j,v in enumerate(a):assert abs(prices[i,j]*10**9-v[-1])<=2
    return dict(rank=r['rank'],arm=label,pick=root,hp=float(prices[0,root]),**count)
def run():
    out=[]
    with service(FULL) as h, service(NARROW) as u,service('proof') as q:
        for r in pilot():
            rank=r['rank']
            if rank not in ['4658','21585','25569','27905','28865','30210','22250']:continue
            cache={}
            results={}
            for a in ['D1','W0','W15','W100']+([] if rank=='22250' else ['D2','F0','V2','C640','R640']):
                flags=13+2*(a=='V2')
                v=partial(u,r,a,flags=flags) if a[0]=='W' else branch(h,r,a,flags=flags,limit=90000)
                assert not v['D'][0][28]
                results[a]=(v['S'][-1][1:],v['D'][0][2])
                if a in ['F0','V2']:assert results[a]==results['D2']
                if a=='W100':assert results[a]==results['D1']
                rec=graphcheck(r,a,v,q,cache)
                rec['digest']=save(f'proofs/{rank}-{a}.gz',v)
                out.append(rec)
            print('verified',rank,len(results),len(cache),flush=True)
            save('proofs/'+rank+'-observer.gz',list(cache.values()))
    table('TREE_CHECK.csv',out)
if __name__=='__main__':run()
