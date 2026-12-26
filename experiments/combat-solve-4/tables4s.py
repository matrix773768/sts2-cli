from freeze4s import *
from statistics import median
LABELS='card hit random_hit death reaction auto choice dist end forced'.split()
def costs():
    v=read(Z4s/'perf.gz');rows=[]
    for name in ('tape','quote','combat'):
        for field in ('cpu','wall','worker','total_cpu'):
            def arm(tag):
                a=[q for q in v['tests']if q['measure']==name and q['arm']==tag]
                def measure(p):return p[field]if field!='total_cpu'else p['cpu']+p.get('physical',0)
                return sum(measure(q)/q['reps']for q in a)/4e6
            x,y=arm('old'),arm('new')
            rows.append(dict(piece=name,metric=field,old_ms=x,new_ms=y,ratio=y/x))
    x,y=[median(r['wall']for r in v['start']if r['arm']==arm)/1e6 for arm in ('old','new')]
    rows.append(dict(piece='boot+menu',metric='wall',old_ms=x,new_ms=y,ratio=y/x))
    table(D4s/'COST.csv',rows);table(D4s/'MICRO.csv',v['micro'])
def stats():
    rows=locked();full=read(Z4s/'scope-candidate.gz');cases=[];events=[];actual=[];trace=[];sums=Counter()
    for j,r in enumerate(rows):
        rank=r['rank'];case=f'C{j+1:02d}';p=read(Z4s/f'run/{rank}.gz');z=p['D'];q=z['quotes']
        c=read(Z4s/f'cold/{rank}.gz');w=c['refs']['D'];n=Counter(c['counts'])
        counts=dict(zip(LABELS,map(sum,zip(*z['events'])),strict=True));sums.update(counts)
        events.append(dict(case=case,**counts))
        labels=[v['label']for v in z['states']]
        b=dict(case=case,origin=f'T{REG[j]:02d}'if j<6 else '',room=r['room'],enc=r['enc'],part=r['part'],source=r['stage'],
            old_gaps='+'.join(r['gaps']),extra='+'.join(r['extra']),result='dead'if z['dead']else'win',loss=z['loss'],self_card=n['self'],
            drinks=w['drink'],discards=w['discard'],start_hp=r['start'][2],actions=len(labels),quotes=len(q),old_steps=n['old'],other=len(c['sides']),
            choices=n['choice'],auto=n['post'],paid_card=w['card_loss'],hidden=n['intermediate'],outside=sum(v['real_outside']for v in q)-n['intermediate'],
            edges=sum(v['edges']for v in q),fast=sum(v['fast']for v in q),open=sum(v['open']for v in q),cut=sum(v['truncated']for v in q),
            rolls=len(c['rolls']),rolls_kill=sum(t[3]>0 for t in c['rolls']),played_rolls=sum(t[4]for t in c['rolls']),
            cpu_ms=z['cpu']/1e6,wall_ms=z['wall']/1e6,peak_quote_ms=max(v['ns']for v in q)/1e6,route=z['switch'],
            played=raw(c['chosen']).decode(),cold=hashfile(Z4s/f'cold/{rank}.gz'))
        cases.append(b)
        for i,t in enumerate(q):
            actual.append(dict(case=case,segment=i+1,den=t['den'],unrepresented=t['unseen'],open=t['open'],truncated=t['truncated'],
                depth=t['depth'],turns=t['turns'],quotes_ms=t['ns']/1e6,score=t['value'],edges=t['edges']))
        if j in (4,5,7,9,15,31):
            for a,t in enumerate(z['states']):
                state=list(map(int,t['state']))
                trace.append(dict(case=case,index=a+1,label=t['label'],action=t['action'],route=z['switch'][a],hp_before='/'.join(map(str,state[3:6])),
                    energy=state[21],block=state[22],choice=state[27],auto=state[79],paid=t['price'],weight=t['weight'],den=t['den']))
    table(D4s/'BATTLES.csv',cases);table(D4s/'EVENTS.csv',events);table(D4s/'QUOTES.csv',actual);table(D4s/'TRACES.csv',trace)
    print('events',sums)
    print('complete',{k:sum(b[k]for b in cases)for k in 'loss self_card drinks discards actions quotes old_steps other choices auto hidden outside edges fast open cut rolls rolls_kill played_rolls'.split()})
    print('quote',len([q for q in actual if q['truncated']]),sum(q['unrepresented']>0 for q in actual),max(q['quotes_ms']for q in actual))
    scope=[];release=[];restrictions=Counter()
    for side in ('Weak','Normal','all'):
        a=[r for r in full if side in ('all',r['room'])]
        b=[v for v in cases if side in ('all',v['room'])]
        old=[r for r in a if not r['gaps']];admit=[r for r in a if r['stage']!='deny']
        delta=[r for r in admit if r['gaps']]
        donors=lambda v:set(r['donor']for r in v)
        scope.append(dict(room=side,n=len(a),prior=len(old),retained=sum(r['stage']=='base'for r in old),lost=sum(r['stage']=='deny'for r in old),
            binding_only=0,now=len(admit),menu=len(admit),added=len(delta),gain_donors=len(donors(delta)),new_donors=len(donors(admit)-donors(old)),
            denied=len(a)-len(admit),attempted=len(b),complete=len(b),new_full=sum(v['source']!='base'for v in b),timeout=0,
            proxies=0,unresolved=0,untested=len(admit)-len(b),loss=sum(v['loss']for v in b),deaths=sum(v['result']=='dead'for v in b)))
        for k in ['base','profile','roster','volley','forced','joint']:
            h=[r for r in admit if r['stage']==k];t=[v for v in b if v['source']==k]
            release.append(dict(room=side,source=k,menu=len(h),donors=len(donors(h)),completed=len(t),probe=sum(v['part']=='probe'for v in t),
                loss=sum(v['loss']for v in t),roll_played=sum(v['played_rolls']for v in t),auto_post=sum(v['auto']for v in t)))
        if side!='all':
            for r in a:
                if set(r['gaps'])and set(r['gaps'])<=TARGET:
                    restrictions[side,'+'.join(r['gaps']),r['stage'],r['why']or 'pass',r['enc']]+=1
    table(D4s/'SCOPE.csv',scope);table(D4s/'RELEASE.csv',release)
    table(D4s/'GATES.csv',[dict(room=r,gaps=g,result=v,reason=e,enemy=i,n=k)for (r,g,v,e,i),k in restrictions.most_common()])
    print(scope)
    costs()
if __name__=='__main__':stats()
