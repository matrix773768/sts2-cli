"""Two independent shifts with no outside reward feedback."""
from bridge2 import *
def quotes(p,r,s,key,j):
    records=[]
    for i in range(2):
        salt=number('independent-Q',key,i)
        v=send(p,'price',r,*s,12,72,salt,j)
        records.append(dict(salt=salt,prices=v['Q']))
    return records
def compare(q,values):
    d=unpack(q)
    if not d['ix']:return
    for b in values:
        a,z=b['prices']
        assert a[:4]==[0,d['base'],d['blen'],d['bpaid']]
        assert z[:4]==[d['ix'],d['word'],d['length'],d['paid']]
        assert [a[4],z[4]]==[d['q0p']-1,d['qjp']-1]
def gaps():
    plan=get('plan.json')
    rows=get('dev.gz')['groups']['L']
    with service('r2',plan['L']['weights']['G']) as p:
        for i,r in enumerate(rows):
            rank=r['rank']
            name=f'gaps/{rank}.gz'
            if (OUT/name).exists():continue
            guard()
            events=[]
            cache={}
            for k,z in enumerate(get(f'L/{rank}.gz')['rolls']):
                b=z['G']
                states=trace(p,r,b)
                seen=cross=last_draw=0
                for step,(line,state) in enumerate(zip(b['steps'],states,strict=True)):
                    q=unpack(line)
                    if q['ix']:
                        assert q['auto'] and q['qjp']<q['q0p']
                        key=sha(raw([r['key'],state]))
                        if key not in cache:
                            cache[key]=quotes(p,r,state,key,q['ix'])
                        compare(line,cache[key])
                        events.append(dict(outer=k,pos=step,key=key,first=int(not seen),cross=cross,
                            after=last_draw,before=int(q['draw']>0 and not q['turn']),
                            paid=q['paid'],mu=q['bpaid'],estimate=(q['q0p']-q['qjp'])/1000))
                    seen+=q['auto']
                    last_draw=int(q['draw']>0 and not q['turn'])
                    cross+=q['turn']
            save(name,dict(events=events,cache=cache))
            if i%16==0:print('gaps',i,rank,len(cache),len(events),flush=True)
def screenings():
    plan=get('plan.json')
    rows={r['rank']:r for r in get('dev.gz')['groups']['L']}
    with service('r2',plan['L']['weights']['G']) as p, service('r2','old') as old:
        for rank in plan['screen']['ranks']:
            r=rows[rank]
            name=f'menu/{rank}.gz'
            if (OUT/name).exists():continue
            guard()
            state=r['state']
            data={}
            for name2,mode in [('old','G'),('G','G'),('T','T'),('E2','E2'),('G4','G4'),('T4','T4'),('wide','wide'),('T1','T1')]:
                a=send(old if name2=='old' else p,'menu',r,*state,mode,12,24)
                A0=a['A']
                if data:assert [m[:11] for m in A0]==[m[:11] for m in data['old']['A']]
                data[name2]=a
            assert all(x['D'][0][1]==len(A0) for x in data.values())
            for method in ['G4','T4']:
                full=[x[-1] for x in data['E2']['A']]
                for j,t in enumerate(data[method]['A']):
                    if t[-1]>=0:assert t[-1]==full[j]
            # New ticket family, separate from every selection and training stream.
            refs=quotes(p,r,state,['first',r['key']],999)
            save(name,dict(prices=data,refs=refs))
            print(rank,len(A0),[v['D'][0][2] for v in data.values()],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='screen':screenings()
    else:gaps()
