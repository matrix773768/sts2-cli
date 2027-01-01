"""Read only verified held records. Compare availability, allocation and execution.
Action labels are for review, never comparison by name; match actual indices at a shared
public prefix. Different aspiration lengths are not counted as different actions."""
from scores7 import *
def world(x):return x['result']['world']
def tape(x):return x['control']['tape']if 'control'in x else world(x)['tape']
def words(q):return '.'.join(map(str,q))
def price(a,k,i):
    if len(a.get('steps',[]))<=k:return None
    d=a['steps'][k]
    m=dict(zip(d['job']['indices'],d['values']))
    return m.get(i)
def disclose(w,j):
    row=next(l for l in reversed(w['search_log'])if l['step']<=j)
    q=row.get('f6',row['f5']);n=row['step']
    assert q['commit']==w['tape'][n:n+len(q['commit'])]and j<n+len(q['commit'])
    return n,row,q
def describe(x,y,r,s,proof):
    a=tape(x);b=tape(y)
    j=next((k for k,(i,v)in enumerate(zip(a,b))if i!=v),None)
    if j is None:
        assert a==b and r['hp']==s['hp']
        return None
    n,row,q=disclose(world(x),j)
    frames=proof(r)['frames'];ref=proof(s)['frames']
    f=frames[j];t=ref[j]
    assert f['board']==t['board']and f['detail']==t['detail']
    assert a[:j]==b[:j]
    want=b[n:j+1];choice=q.get('pick',0)
    match=lambda w:w[:len(want)]==want
    offer=q.get('offer',{});options=offer.get('words',[q['commit']])
    support=[k for k,w in enumerate(options)if match(w)]
    old=sum(match(z['actions'])for z in row['options'])
    prefixes=sum(match(z['prefix']+[z['reveal_action']])for z in row['prefixes']if z.get('event'))
    a0=q.get('result7',{})
    quoted=[k for k in support if price(a0,0,k)is not None]
    rollout=[k for k in support if price(a0,1,k)is not None]
    checked=[k for k in support if price(a0,2,k)is not None]
    intersect=[i for i,w in enumerate(options)if len(w)<len(want)and want[:len(w)]==w]
    category=('confirmed'if checked else 'rollout'if rollout else 'boundary'if quoted else 'offered'if support else
              'omitted'if old or prefixes else 'shorter'if intersect else 'absent')
    return dict(id=r['id'],cell=r['cell'],arm=r['arm'],against=s['arm'],enc=r['enc'],gain=int(r['hp'])-int(s['hp']),
       flips=int(r['win'])-int(s['win']),drinkDelta=int(r['drink'])-int(s['drink']),step=j,fromStep=n,turn=f['board']['turn'],
       before=f['board']['hp'],block=f['board']['block'],energy=f['board']['energy'],new=f['menu'][a[j]],ref=f['menu'][b[j]],
       chosen=words(q['commit']),desired=words(want),n=len(options),pick=choice,kind=offer.get('kinds',['single'])[choice],
       old=old,prefix=prefixes,covered=words(support),shorter=len(intersect),price=words(quoted),roll=words(rollout),
       checked=words(checked),phase=category,budget=row['stats']['steps'],full=int(row['stats']['steps']==x['cfg']['limit']),
       nextOwn=frames[j+1]['menu'][a[j+1]]if j+1<len(a)else'',nextOther=ref[j+1]['menu'][b[j+1]]if j+1<len(b)else'')
def own(x,r,proof):
    w=world(x);frames=proof(r)['frames']
    rows=[]
    for l in w['search_log']:
        q=l['f6'];a=q.get('result7',{});steps=a.get('steps',[])
        if len(steps)<=2:continue
        j=l['step'];old=a['base'];pick=a['pick'];winner=(pick!=old)
        if not winner:
            available=[t for t in a['focus']if t!=old and a['values'][t]is not None]
            if not available:continue
            compare=max(available,key=lambda i:a['values'][i])
        else:compare=old
        def val(i):return price(a,i,pick),price(a,i,compare)
        def gap(i):
            p,c=val(i);return p-c if p is not None and c is not None else None
        z=q['offer'];words0=z['words'];k=j+len(q['commit'])
        if a['reason']=='contest':assert a['values'][pick]is not None and a['values'][compare]is not None
        else:continue
        def line(t):return frames[j]['menu'][words0[t][0]]
        def state(p):return frames[p]['board']['hp']if p<len(w['tape'])else r['hp']
        d=dict(id=r['id'],cell=r['cell'],step=j,turn=l['turn'],switch=int(winner),sides=len(words0),
            checked=words(a['focus']),n1=len(steps[2]['job']['keys']),n2=len(steps[3]['job']['keys']),origin=a['initial'],
            old=old,pick=pick,compare=compare,chosen=words(words0[pick]),alternative=words(words0[compare]),
            tag=z['kinds'][pick],other=z['kinds'][compare],action=line(pick),ref=line(compare),C=gap(0),R=gap(1),R14=gap(2),third=gap(3),
            start=a['prior'][pick]-a['prior'][compare],after=a['values'][pick]-a['values'][compare],
            windows=len(a['windows']),hp0=state(j),hp1=state(k),
            nextAction=frames[k]['menu'][w['tape'][k]]if k<len(w['tape'])else'',hp=r['hp'])
        rows.append(d)
    return rows
def analyze(label,group,review,records,write=False):
    pairs=[('Fast','P'),('Fast','N'),('Fast','T'),('Plan','P'),('Plan','T'),('Plan','Fast'),('Plan','Uniform'),('Plan','Gap'),('Plan','More')]
    allvotes=[];options=[];c=Counter()
    for i,(r,b)in enumerate(load(H/(group+'.gz'))):
        id=r['id']
        files={m:load(W/label/m/(id+'.gz'))for m in sorted(set(q for p in pairs for q in p))}
        idx={m:records[id,m]for m in files}
        cache={}
        def lookup(r):
            assert r['id']==id
            key=r['proof']
            if key not in cache:cache[key]=load(W/review/key/(id+'.gz'))
            return cache[key]
        for m,n in pairs:
            one=describe(files[m],files[n],idx[m],idx[n],lookup)
            if one is not None:
                options.append(one)
                if m=='Fast'and n=='P':c[one['phase']]+=1
        allvotes.extend(own(files['Plan'],idx['Plan'],lookup))
        if i%60==0:print('paths',i,len(allvotes),len(options),flush=True)
    print('candidates',c)
    print('plan finalists',len(allvotes),sum(t['switch']for t in allvotes),flush=True)
    if write:
        for m,n in pairs:
            z=[r for r in options if r['arm']==m and r['against']==n]
            if z:table('PATH_'+m+'_'+n,z)
        for cell in ('1','2'):
            rows=[t for t in allvotes if t['cell'].startswith(cell)]
            for j in range(0,len(rows),950):
                table('REPRICE_'+cell+'_'+str(j//950),rows[j:j+950])
    return allvotes,options
def full():
    config=load(D/'FROZEN.json')['plan']
    results={(r['id'],m):r for m in config['arms'] for r in read('FIGHT_'+m)}
    analyze(config['rounds'][0],'locked',config['review'],results,True)
def trial():
    import f7_pilot
    rows=rows_at(['trialRing','trialRingB'],'scout',f7_pilot.ORDER.split(','),'trialRingFull')
    analyze('trialRing','scout','trialRingFull',{(r['id'],r['arm']):r for r in rows})
if __name__=='__main__':(trial if 'trial'in sys.argv else full)()
