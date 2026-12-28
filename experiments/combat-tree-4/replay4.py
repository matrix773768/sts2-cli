"""Independent settlement checks using the pinned G3, v35p and pre-extension net3 readers."""
from match4 import *
def physical():
    import physical4 as ph
    x=lock();t=ph.init()
    g=t.b.Probe('g3');c=Counter();later=[]
    try:
        for i,r in enumerate(group('native')):
            d=get(f'native/{i}.gz')
            assert d['entry']==r['entry'] and d['key']==0
            for a,v in d['games'].items():
                path=g(**ph.gg.coords(r),actions=v['tape'])
                assert len(path)==len(v['tape'])+1
                assert path[0]['enc'][:2]==[r['enc'],r['room']]
                assert path[-1]['settled']==v['settled'] and v['death']==(v['settled']==0)
                assert [u['detail'][j]for u,j in zip(path,v['tape'])]==v['moves']
                assert [u['paid']for u in path[1:]]==v['events']
                assert sum(max(0,a-b)for u in path[1:]for a,b in u['paid'])==v['loss']
                assert sum(s.startswith('DrinkPotion')for s in v['moves'])==v['drink']
                c['native']+=1;c['actions']+=len(v['moves'])
        for i,r in enumerate(x['later']):
            z=get(f'later/{i}.gz');q=z['q'];e=z['v'];assert q['seed']==r['world']
            if 'error'in e:c['unresolved']+=4;continue
            for name,v in zip(('M51','M173','J51','J173'),e['runs'][0],strict=True):
                if 'error'in v:c['unresolved']+=1;continue
                path=g(seed=q['seed'],prefix=q['actions'],init=True,actions=[j for j,b in v['steps']])
                assert path[0]['board']==e['entry']['board']and path[0]['board']['hp']==r['hp']
                assert [u for h in path[1:]for u in h['paid']]==v['events']
                assert path[-1]['settled']==v['hp'] and (v['hp']<=0)==v['death']
                assert sum(h['detail'][j].startswith('DrinkPotion')for h,(j,b)in zip(path,v['steps']))==v['pots']
                for u,(j,b)in zip(path[1:],v['steps'],strict=True):
                    assert u['index']==j and sum(max(0,a-b0)for a,b0 in u['paid'])==b
                for at,best,prices in v['trace']:
                    scores=[t[1]+t[2]+128*t[3]for t in prices]
                    assert abs(min(scores)-scores[best])<1e-4
                later.append(dict(i=i,act=r['act'],enc=r['enc'],model=name,hp=v['hp'],dead=int(v['death']),paid=v['loss'],pots=v['pots'],fallback=len(v['miss']),ms=v['wall']/1e6))
                c['later']+=1;c['later_actions']+=len(path)-1
    finally:g.close()
    print(c)
    table('LATER.csv',later);save('checks/g3.json',c)
def trace(p,r,key,v,prefix=None):
    ts=v.get('T',[])
    tape=[z[1:3]for z in ts];costs=[[z[3],z[22]]for z in ts]
    if 'X'in v:
        f,=v['X'];tape.insert(0,f[:2]);costs.insert(0,f[2:4])
    q=ask(p,r,'trace',[key,*[x for row in tape for x in row]])
    assert q['C']==costs and q['B'][0]==v['B'][0][1:3] and sum(z[0]for z in costs)==v['B'][0][0]
    if 'H'in v:assert [z[13:]for z in v['H']]==q['S']
    return len(costs)
def math():
    x=lock();c=Counter();models=x['models'][:6]
    with serve('v35p')as p,serve('net3',models)as p0:
        for label in ['test','weak']:
            rr=group(label)
            for j,(i,k,t,w,e)in enumerate(x['data'][label]):
                d=get(f'{label}/{j}.gz');r=rr[i]
                assert d['entry']==e and d['world']==w and r['entry']==e
                for a,v in d['games'].items():
                    c['frames']+=trace(p,r,t,v);c['games']+=1
                    if i in (0,50,106,88,55,71)and not k:
                        old=ask(p0,r,'fight5',cfg(*x['arms'][a])+[t,0,0])
                        assert old['B'][0][:3]==v['B'][0][:3]and [z[:11]for z in old['T']]==[z[:11]for z in v['T']]
                        c['old']+=1
                for step in d['grid'].values():
                    for v in step.values():c['forced_frames']+=trace(p,r,t,v);c['forced']+=1
    print(c);save('checks/replay.json',c)
def population():
    x=lock();rr=group('fit');plan=get('fit01/plan.gz')['assigned']
    tmp=[];c=Counter()
    with serve('v35p')as p,serve('net3')as p0:
        for i in range(0,len(plan),16):
            for j,v in enumerate(get(f'fit01/{i}.gz')['data']):
                idx,t=plan[i+j];r=rr[idx]
                c['fit_frames']+=trace(p,r,t,v);c['fit']+=1
                g=ask(p0,r,'fight5',cfg(-1,0)+[t,0,0])
                assert g['B'][0][1] and sum(z[3]for z in g['T'])==g['B'][0][0]
                q=g['T'][0][6]/1e9
                tmp.append([idx,t,r['master'],r['enc'],q,v['B'][0][0],g['B'][0][0],tape(g)])
                if j==0:
                    for k,seq in enumerate(v['L']):
                        a=tape(v)[:k+1]+[[seq[m],seq[m+1]]for m in range(0,len(seq),4)]
                        w=ask(p,r,'trace',[t,*[n for pair in a for n in pair]])
                        assert w['B'][0][0]and w['C'][k+1:]==[seq[m+2:m+4]for m in range(0,len(seq),4)]
                        assert sum(z[0]for z in w['C'][k+1:])==v['T'][k][19]
                        c['F']+=1
    print(c);save('checks/g-direct.gz',tmp);save('checks/population.json',c)
    areas=defaultdict(lambda:defaultdict(list))
    for _,_,w,enc,q,e,g,a in tmp:
        for name in ['ALL',enc,'G<5'if q<5 else 'G5-15'if q<15 else 'G15+']:
            areas[name][w].append((g,e))
    out=[]
    for k,world in areas.items():
        g,e=[mean(mean(v[j]for v in games)for games in world.values())for j in [0,1]]
        out.append(dict(group=k,worlds=len(world),n=sum(map(len,world.values())),legacy=g,E58=e,saved=g-e))
    table('TEACHER.csv',out);print(out[0])
if __name__=='__main__':
    for k in sys.argv[1:]:globals()[k]()
