from habitat4 import *
def mean(z):return st.mean(z)if z else 0
def evidence(y):
    a=y['log'];b=[p['ledger']for p in a]
    readers=collections.Counter(i[0]for t in b[1:]for i in t['used']if i[3])
    changed=collections.Counter(i[0]for t in b[1:]for i in t['used']if i[3]and any(i[5]))
    return dict(steps=len(a),choices=sum(len(p['rank'])>1 for p in a),queries=sum(t['evaluated']for t in b),
        consulted=sum(t['evaluated']>0 for t in b),traces=sum(bool(t['used']) for t in b),
        shared=sum(t['fresh']>0 for t in b),pre_hit=sum(any(i[3]for i in t['used'])for t in b[1:]),
        pre_diff=sum(any(i[3]and any(i[5])for i in t['used'])for t in b[1:]),
        persistent=max(readers.values(),default=0),nonzero=max(changed.values(),default=0),
        opener=sum(u['pre']and u['tier']==0 and u['accepted'] for u in b[0]['trials']),
        deep=sum(u['pre']and u['tier']>0 and u['accepted'] for u in b[0]['trials']),
        initial=b[0]['pre_edges'],probes=sum(t['online_edges']for t in b),
        refreshed=sum(len(t['renew'])for t in b),refused=sum(t['refused']for t in b),
        within=sum(p['work'][4] for p in a),moves=sum(p['work'][0]for p in a),
        third=sum(t['third']for t in b))
def paired():
    results=[];single=[];outputs=[]
    for name in ('CHECKS','EFFECT'):
        for item in get(D/f'{name}.json')['plan']['tasks']:
            key=item['key'];j=item['j'];z=item['z']
            for m in 'FT':
                sample=[];save=loss=0;used=[]
                for k in range(item['count']):
                    pair=[get(W/f'validation/{key}-{k}-{i}-{m}.gz')for i in [0,1]]
                    f,o=pair;assert f['condition']==o['condition']
                    assert f['segment'][:z+1]==o['segment'][:z+1]
                    for i,p in enumerate(pair):
                        y=p['result'];u=p['segment']
                        assert p['word']==item['arms'][i]==y['tape'][:len(u)-1]
                        if key=='pin':
                            assert u[-1]['board']['hp']==61 and u[-1]['board']['enemies'][0]['hp']==69 and u[-1]['board']['turn']==2
                            if not i:assert u[-2]['board']['top'][0]['kind']=='Bash'
                        if m=='F'and key=='pin':
                            play=[t for t in y['log']if t['turn']==2]
                            used.append((i,any('PlayCard'in t['state'][1][t['a']]and
                                t['state'][0]['hand'][int(t['state'][1][t['a']].split('hand_idx: ')[1].split(',')[0])]['kind']=='Bash'for t in play)))
                    a,b=f['result'],o['result'];d=a['settled']-b['settled']
                    sample.append(d);save+=a['won']and not b['won'];loss+=b['won']and not a['won']
                    single.append(dict(case=key,m=m,j=j,z=z,k=k,ticket=f['condition'],F=a['settled'],other=b['settled'],diff=d,
                           Fpaid=a['paid'],otherpaid=b['paid'],Fpotion=a['drink'],otherpotion=b['drink']))
                if used:print(key,'T2 Bash',sum(x for i,x in used if i==0),sum(x for i,x in used if i==1))
                results.append(dict(case=key,j=j,z=z,ref=item['reference'],m=m,n=len(sample),delta=mean(sample),sd=st.stdev(sample),
                    positive=sum(x>0 for x in sample),negative=sum(x<0 for x in sample),best=max(sample),worst=min(sample),rescued=save,dropped=loss))
    table('WORLDS',single);table('FOLLOW',results)
def development():
    out=[];traces=[];quotes=[]
    for j,r in enumerate(dev()):
        answer=lambda m:get(W/f'field/{m}-{j}.gz')['result']
        f=answer('F');s=get(W/f'secret/{j}.gz')['result']
        assert f['tape']==s['tape']and s['checks']==len(s['tape'])
        for m in 'OHQRFA':
            y=answer(m);proof=get(HOST/f'proof/field/{m}-{j}.gz')['result']
            assert y['tape']==proof['tape']
            out.append(dict(m=m,j=j,group=r['cell'],id=r['id'],won=int(y['won']),hp=y['settled'],paid=proof['paid'],drink=proof['drink'],diff=f['settled']-y['settled'],different=int(y['tape']!=f['tape']),seconds=y['request']/1e9,**evidence(y)))
        first=f['log'][0]
        for m in 'OHQRFAV':
            y=answer(m)if m!='V'else get(W/f'deletion/{j}.gz')['result'];b=y['log'][0]
            assert b['state']==first['state']
            assert [v[0]for v in b['rank']]==[v[0]for v in first['rank']]
            for u in b['rank']:
                quotes.append(dict(j=j,m=m,a=u[0],paid=u[1],value=u[2],label=u[3],chosen=int(b['a']==u[0])))
        for n,b in enumerate(f['log']):
            t=b['ledger'];prev=b['state'][0];menu=b['state'][1]
            fmt=lambda z:orjson.dumps(z).decode()
            traces.append(dict(j=j,z=n,turn=b['turn'],hp=b['hp'],a=b['a'],name=menu[b['a']],n=len(b['rank']),value=b['value'],
                hand=','.join(v['kind']for v in prev['hand']),top=','.join(v['kind']for v in prev['top']),
                target=','.join(str(v['hp'])for v in prev['enemies']),used=fmt([p[0]for p in t['used']]),renew=fmt(t['renew']),
                changed=fmt([p[:4]+[p[5]]for p in t['used']if any(p[5])]),rejected=t['refused'],asked=t['evaluated']))
    table('DEV',out);table('QUOTES',quotes);table('STEPS',traces)
def trajectory():
    events=[];cost=[];cold=[]
    for j,r in enumerate(dev()):
        f,b=[get(W/t/f'{j}.gz')['result']for t in ('forward','back')]
        path=W/f'rebuild/{j}.gz'
        if path.exists():
            y=get(path)['result'];log=y['log'];x=[t['reconstruction']for t in log]
            cold.append(dict(j=j,n=len(x),edges=sum(t[0]for t in x),further=sum(t[1]for t in x),
                reused=sum(sum(t['ledger']['ns'])for t in log),rebuilt=sum(t[1]+sum(t[3])for t in x),
                details=sum(len(t['detail'])for t in log)))
        axes=('book','total')
        sums=dict.fromkeys(axes,0);pos=dict.fromkeys(axes,-1);neg=dict.fromkeys(axes,-1)
        saved=rerank=flip=0
        for z,(a,u)in enumerate(zip(f['log'],b['log'],strict=True)):
            q=[a,u];v=[p['comparison']for p in q]
            assert v[0]['a']==v[1]['a']and v[0]['rank']==v[1]['rank']
            def fees(p,k):return mean([sum(t['ledger']['ns']) if k=='book'else t['time'][0]for t in p])
            gap={k:fees(v,k)-fees(q,k)for k in axes}
            for k in axes:
                sums[k]+=gap[k]
                if sums[k]>0 and pos[k]<0:pos[k]=z+1
                if sums[k]<=0:neg[k]=z+1
            edges=v[0]['ledger']['online_edges']-a['ledger']['pre_edges']-a['ledger']['online_edges']
            saved+=edges;rho=max(abs(l[2]-r[2])for l,r in zip(v[0]['rank'],a['rank'],strict=True))
            flip+=a['a']!=v[0]['a'];rerank+=rho>1e-7
            events.append(dict(j=j,z=z,turn=a['turn'],a=a['a'],r=v[0]['a'],max_delta=rho,saved_edges=edges,probe_gap=gap['book'],
                net_probe=sums['book'],net_whole=sums['total'],pre=mean([w['ledger']['ns'][0]for w in q]),
                R=fees(v,'book'),F=fees(q,'book'),totalF=fees(q,'total'),totalR=fees(v,'total')))
        cost.append(dict(j=j,n=len(f['tape']),steps=saved,quotes=rerank,changes=flip,first=pos['book'],lasting=neg['book']+1 if sums['book']>0 else -1,final=sums['book'],
            first_full=pos['total'],last_full=sums['total']))
    table('SAME',events);table('RETURN',cost);table('REBUILD',cold)
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()
