"""Light tables, anonymous IDs. Edge counters count work. Observations count real stops."""
from lock7 import *
import statistics as st
def csv(n,t):return csv5(D/(n+'.csv'),t)
def join(rows):return '|'.join(map(str,rows))
def main():
    locked();allr=pins();sub=chosen7();bind7()
    keys={r['key']:r for r in sub};tlog=read(Z/'observed.gz')
    moves=[];blocks=Counter();parts=[];quotes=[];trials=[];cost=[];stats=Counter();routes=Counter();drinks=Counter()
    seen={};people=set();allbefore=set();allafter=set();gained=set()
    for r,v,b in zip(allr,read(Z/'scan/b1.gz'),read(Z/'release.gz'),strict=True):
        ok=b['passed'];new=ok and not v['old'];key=b['key']
        assert key==v['key']==sha(raw([r['entry'],r['donor']]))
        case=keys.get(key,{}).get('case','');room=r['room'];who=r['donor']
        groupname=('retained'if ok else 'lost')if v['old']else ('joint'if v['names']and v['pp']else 'power'if v['names']else 'potion'if v['pp']else 'other')+('.pair'if v['pair']else'')
        if not v['old']and not ok:groupname='blocked'
        if v['old']:allbefore.add(who)
        if ok:allafter.add(who)
        if new:gained.add(who)
        if case:assert ok
        people.add(who);seen[key[:16]]=who
        if v['names']or v['pp']:blocks.update((room,k)for k in b['blocks'])
        moves.append(dict(id=key[:16],room=room,group=groupname,s6=int(v['old']),power=join(v['names']),pp=int(v['pp']),pair=int(v['pair']),old=join(v['previous']),static=int(v['static']),menu=int('menu'in v),raw=int('quote'in v),s7=int(ok),case=case,full=int(bool(case)),blocks=join(b['blocks'])))
    assert len(seen)==8192
    csv('MOVEMENT',moves)
    print('people',len(people),len(allbefore),len(allafter),len(gained),len(gained-allbefore))
    for room in ['Weak','Normal','all']:
        for key in ['all','retained','lost','power','potion','potion.pair','joint','joint.pair','blocked']:
            t=[v for v in moves if room in ('all',v['room'])and key in ('all',v['group'])]
            parts.append(dict(room=room,group=key,count=len(t),donors=len({seen[v['id']]for v in t}),**{k:sum(r[k]for r in t)for k in ['s6','static','menu','raw','s7','full']}))
    csv('SCOPE',parts)
    csv('BLOCKS',[dict(room=room,reason=k,n=n)for (room,k),n in blocks.most_common()])
    for r,obs in zip(sub,tlog,strict=True):
        k=r['case'];data=read(Z/f'final/b1/{k}.gz');v=data['D'];cold=read(Z/f'cold/b1/{k}.gz')
        source='R6'if r['role']=='reg'else 'E+'if r['target']==PP else 'E'
        offers=[s['options']for s in obs['steps']if s['options']]
        installs=[s['installed']for s in obs['steps']if s['installed']]
        hits=obs['counts'];realays=sum(hits.values())
        stats.update(installs);routes.update(hits)
        got=[];skip=outside=offset=0
        for i,q in enumerate(v['quotes']):
            pos=offset;offset+=len(q['path'])
            if q['den']==4896 and source=='E+':
                assert q['real_outside'];outside+=1
                ix=v['states'][offset]['action']-98
                if ix==3:skip+=1
                else:got.append(offers[0][ix])
            quotes.append(dict(case=k,index=i,offset=pos,path=join(q['path']),**{j:t for j,t in q.items()if j not in ('path','uses')},events=join(v['events'][i])))
        drinks.update(got)
        assert outside==len(offers)
        trial=dict(case=k,id=r['key'][:16],role=r['role'],source=source,target=r['target'],room=r['room'],steps=len(v['states']),sides=len(cold['sides']),loss=v['loss'],dead=v['dead'],drinks=cold['refs']['D']['drink'],use=len(offers),options=join(offers[0])if offers else '',skip=skip,chosen=join(got),outside=outside,installed=join(installs),target_install=int(bool(set(installs)&({r['target']}if source=='E'else set(got)))),listeners=join(hits),windows=realays,target_windows=sum(n for name,n in hits.items()if name in got or name==r['target']),quotes=len(v['quotes']),actual_fast=v['switch'].count('F'),**{n:sum(q[n]for q in v['quotes'])for n in 'nodes edges hits fast roots barriers rows generated expanded support truncated discarded reused'.split()})
        trials.append(trial)
        for a in 'UD':
            t=data[a]
            cost.append(dict(case=k,source=source,path=a,cpu_ns=t['cpu'],native_ns=t['physical'],wall_ns=t['wall'],first_ns=t['quotes'][0]['ns'],planning_ns=sum(z['ns']for z in t['quotes']),peak_rows=max(z['peaks']for z in t['quotes']),truncated=trial['truncated'],edges=trial['edges'],fast=sum(z['fast']for z in t['quotes'])))
    csv('BATTLES',trials);csv('QUOTES',quotes);csv('COST',cost)
    for source in ['R6','E','E+','transfer','all']:
        a=[v for v in trials if source in ('all',v['source'],v['role'])]
        print(source,len(a),{k:sum(v[k]for v in a)for k in 'steps sides loss dead use skip outside target_install windows target_windows edges hits fast quotes truncated'.split()},'activated',sum(v['target_windows']>0 for v in a))
    csv('MICRO',[dict(case=t['case'],tag=t['tag'],run=t['run'],**dict(zip(['copy','menu','step','cache','chance'],t['micro'])),quote5_ns=t['quote']['wall'],**{v:t[v]for v in ('edges','cap','wall','cpu','physical')})for t in read(Z/'perf.gz')])
    observations=[];catalog=read(Z/'lead.gz');_,src=extract();assert src==read(Z6/'pre.json')['source']
    triggers=read(Z/'trigger/r2.gz')['ok']
    for j,(name,w)in enumerate(powers7().items(),1):
        deck=catalog['decks'][name];up=catalog['decks'][name+'+']
        assert deck['powers']==catalog['rows'][name]['powers']
        rows=[x for x in triggers if x['name']==name]
        assert len(rows)==2
        n=next(k for k in src if k.endswith('.rs')and '/cards/ironclad/'in k and re.search('id: CardId::'+name+r'\b',(CR/k).read_text('utf8')))
        observations.append(dict(ticket=j,kind=name,code=canon(w)[0],cost=deck['card']['base_cost'],upcost=up['card']['base_cost'],power=deck['powers'][0][0],base=deck['powers'][0][1],plus=up['powers'][0][1],source=Path(n).stem,den=4896,wire=j+64,controlled=len(rows),granted=drinks[name],installed=stats[name],observed_windows=routes[name],base_trace=join(rows[0]['tape']),grant_trace=join(rows[1]['tape'])))
    csv('POOLS',observations)
    risk=[]
    for tag in ['risk/r1','risk/r2','counter']:
        v=read(Z/(tag+'.gz'))
        for t in v if type(v)==list else v['ok']+v['errors']:
            risk.append(dict(version=tag,name=t['name'],outcome='pass'if 'error'not in t else 'fixture'if 'j'not in t else 'mismatch',first=t.get('j',''),tape=join(t['tape']),kept=int(tag!='risk/r1'and 'error'not in t)))
    csv('RISK',risk)
    data=[]
    for k,r in read(Z/'q.gz').items():
        for v in r['trials']:
            q=v['q'];data.append(dict(case=k,law=r['d'],truth=r['truth'],arm=v['arm'],j=v['j'],seed=v['seed'],tickets=join(v['tickets']),distinct=v['diversity'],estimate=v['estimate'],error=v['error'],cpu=v['cpu'],wall=v['wall'],path=join(q['path']),**{k:q[k]for k in ('value','edges','generated','expanded','truncated','discarded')}))
    csv('INTEGRATION',data)
if __name__=='__main__':main()
