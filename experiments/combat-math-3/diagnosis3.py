from roots3 import *
from ablate3 import nextpos
def ref(tag,r):
    n=r['s'];p=Z3/f"proof/{tag}-{n}.gz"
    if not p.exists()and tag=='secondary'and n==955071:p=Z3/'proof/main-955071.gz'
    if not p.exists():return {}
    q=read(p);g,h,b,e,d=st=state(r['root'])
    assert q['root']==r['public']and q['lo']==q['hi']and q['mass']=='0'
    assert set(q['options'])=={dp.show(a)for a in rules4.segments(4,g,h,e)}
    assert min(F(v[1])for v in q['options'].values())==F(q['lo'])
    for k,(paid,l,u)in q['options'].items():
        assert l==u and paid==boundary(st,k.split())[0]and F(l)>=paid
    return q
def diagnosis():
    roots=[];details=[];cache=Counter();shifts=Counter();groups={}
    for tag in ('main','secondary'):
        for s in read(Z3/'open.json')['roots']:
            file=Z3/f'{tag}/{s}.gz'
            if not file.exists():continue
            r=read(file)
            if 'root'not in r:
                print('equivalent',s,r['skipped']);continue
            z=state(r['root']);q=ref(tag,r);n=r['inside'];paths={}
            def add(k,p,t='',value='',ns='',cpu='',leaf='',mode='',cache='',pre=z,asked='',reason='',attempts=1):
                key=tag+'-'+str(s);a=dp.show(p);sig=same(pre,p)if p else ''
                row=dict(root_id=key,public_sha256=r['public'],segment_position=n,arm=k,requested_depth=asked or t,completed_depth=t,
                    leaf=leaf,execution=mode,cache=cache,status='ok'if p else 'cap',action=a,decision_value=value,
                    qstar_low='',qstar_high='',vstar_low='',vstar_high='',cpu_ns=cpu,reason=reason,trace_ref=f'{tag}/{s}.gz',
                    actual_step=r['at'],projected=sha(raw(pre)),latency_ns=ns,signature=sig,regret='',first_action_Q='',calls=attempts)
                if q and p and pre==z:
                    v=q['options'][a];first=min(F(x[1])for m,x in q['options'].items()if m.split()[0]==p[0])
                    row.update(qstar_low=v[1],qstar_high=v[2],vstar_low=q['lo'],vstar_high=q['hi'],regret=float(F(v[1])-F(q['lo'])),first_action_Q=float(first))
                details.append(row)
                paths[k]=(sig,a,row['regret'])
            a=r['quotes'][n];hist=a[-1]if a else {}
            add(r['left'],r['a'],hist.get('t',''),hist.get('answer',{}).get('lo',''),sum(x['wall']for x in a),leaf='wide',mode='historical per action',cache='reset',attempts=len(a))
            add(r['right'],r['b'],r['t']or '',r['price'].get('value','')if not n else '',leaf='G'if tag=='main'else 'wide',mode='historical',cache='battle'if tag=='main'else 'reset')
            if q:add('reference',q['path'],16,q['lo'],q['stats'][-1],leaf='L=0 U=inf',mode='all segments',cache='cold')
            if tag=='main':
                eff=read(Z3/f'effects/{s}.gz');assert eff['public']==r['public']
                for k,v in eff['out'].items():
                    phase,m,t=k.split('-');m=int(m)
                    pre=nextpos(z,eff['out']['cold-2-5']['path'][0])if phase.startswith('child')else z
                    add(k,v['path'],v['t'],v['v'],v['ns'],v['cpu'],{2:'G',3:'wide',4:'one focus'}[m%10],'q1 unpruned'if m>10 else 'q1',phase,pre,reason='child after q1 first'if pre!=z else '')
                    cache.update({phase+'_ns':v['ns'],phase+'_n':1,phase+'_visits':v['visits'],phase+'_hits':v['hits']})
                for w in eff['wide']:
                    a=w['logs']
                    if not w.get('signature'):continue
                    p=w['path'];at=state(r['start'])
                    if p[:n]==r['common']:at=z;p=p[n:]
                    add(w['policy'],p,'/'.join(str(i['t'])for i in a),a[0]['q']['lo'],sum(i['wall']for i in a),sum(i['cpu']for i in a),'wide','reprice','per action',at,
                        reason='value at segment start, shared calls counted in both',attempts=len(a))
                def eq(i,j):return int(paths[i][0]==paths[j][0])
                for i,j in [('cold-2-2','cold-2-5'),('cold-2-3','cold-2-5'),('cold-3-2','cold-2-2'),('cold-4-2','cold-2-2'),('cold-3-2','cold-3-5'),('cold-3-5','cold-2-5'),('drop','maintain'),('drop','plus'),('cold-2-5','g6'),('cold-12-2','cold-2-2'),('cold-13-2','cold-3-2')]:
                    if i in paths and j in paths:
                        name=i+'/'+j
                        shifts[name+' n']+=1;shifts[name+' diff']+=1-eq(i,j)
                if q:
                    for k,(_,a,reg)in paths.items():
                        if reg!='':groups.setdefault(k,[]).append(reg)
            roots.append(dict(tag=tag,s=s,at=r['at'],inside=n,hp=r['hp'],core=' '.join(map(str,z[0])),energy=z[3],block=z[4],hand=r['hand'],bag=r['bag'],
                left=r['left'],right=r['right'],L=dp.show(r['a']),R=dp.show(r['b']),lossL=r['outcome'][r['left']][0],lossR=r['outcome'][r['right']][0],
                immediateL=r['chosen'][0][0],immediateR=r['chosen'][1][0],V=float(F(q['lo']))if q else '',regL=paths[r['left']][2],regR=paths[r['right']][2],digest=r['public']))
    table(D3/'ROOTS.csv',roots);table(D3/'DIAGNOSTIC.csv',details)
    print(shifts)
    for k,v in groups.items():print(k,len(v),sum(x==0 for x in v),round(sum(v),4),[round(x,2)for x in v])
    print({k:v for k,v in cache.items()if k.startswith('child')})
    put3(D3/'FACTORS.json',dict(shifts=shifts,cache=cache,regrets=groups))
def equivalent():
    rows=[];G={};offsets=Counter()
    for idx,r in enumerate(math3.read(Z3/'plan.csv')):
        if r['deck']!='R' or r['arm']=='Cplus':continue
        v=read(Z3/f'check/{idx:02}.gz')['record'];s=r['master']
        parts=v['row']['log']['parts']if r['arm']=='G6'else v['row']['parts']
        z=[]
        for a in parts:
            p=a['path']if 'path'in a else [dp.ACT[k]for k in a['tries'][-1]['path']]
            st=state(a['root']);z.append((st,same(st,p),p))
        G[s,r['arm']]=z
    for s in sorted({s for s,_ in G}):
        a=G[s,'G6'];b=G[s,'X']
        j=next((i for i,(u,v)in enumerate(zip(a,b))if u[:2]!=v[:2]),min(len(a),len(b)))
        ok=j==len(a)==len(b)
        rows.append(dict(master=s,segments_G=len(a),segments_X=len(b),boundary_equal=int(ok),first=''if ok else j,
            plan_G=''if j>=len(a)else dp.show(a[j][2]),plan_X=''if j>=len(b)else dp.show(b[j][2])))
    print('equivalent',sum(a['boundary_equal']for a in rows));table(D3/'BOUNDARIES.csv',rows)
if __name__=='__main__':diagnosis();equivalent()
