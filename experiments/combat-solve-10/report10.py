"""First synchronized pair per donor, no replacement. All timing ratios include reverse trials."""
from local10 import grouped,rnd,word
from methods10 import *
from statistics import mean,median
from report9 import interval
LABELS=('trial','matched','curve')
def stats(rec,arm):
    if arm=='P':return {}
    q=rec['quotes']
    base=dict(plans=len(q),search=sum(t['ns']for t in q),engine=rec['split'][0],adapt=rec['split'][1],menus=rec['split'][2],choose=rec['split'][3],edge=rec['split'][4])
    if arm=='r':return base
    for k in FIELDS[2:]:base[k]=sum(t[k]for t in q)
    base.update(added_win=sum(t['winner']>=t['initial']for t in q),fresh_win=sum(t['pool'][t['winner']][5]for t in q),
        requests=sum(bool(t['signals'])for t in q),signals=sum(len(t['signals'])for t in q),turn_plan=sum(t['pool'][t['winner']][3]for t in q),
        tie=sum('tiebreak'in t for t in q),tie_changed=sum('tiebreak'in t and t['winner']!=t['tiebreak']['before']for t in q))
    observed=kept=0
    for x,y in zip(q,q[1:]):
        hit=[p[1:]for p in x['changes']if p[0]==y['key']]
        assert len(hit)<=1
        observed+=bool(hit);kept+=bool(hit and hit[0]==y['pool'][y['winner']][:2])
    return dict(**base,observed=observed,kept=kept)
def one(meta,label,rec,baseline,ref,wave,unit):
    t=rec['clock'];a=rec['arm']
    assert unit['ok']and unit['loss']==rec['loss']and unit['settled']==rec['settled']
    assert t['wall']==t['end'][0]-t['start'][0]and t['cpu']==t['end'][1]-t['start'][1]
    return dict(batch=label,rank=meta['rank'],room=meta['room'],enemy=meta['enemy'],donor=meta['donor'],wave=wave,arm=a,
      loss=rec['loss'],saved=ref['loss']-rec['loss'],r_loss=ref['loss'],drink=rec['drink'],discard=rec['discard'],
      death=int(rec['death']),rdeath=int(ref['death']),settled=rec['settled'],steps=len(rec['tape']),wall=t['wall'],cpu=t['cpu'],
      r_wall=ref['clock']['wall'],r_cpu=ref['clock']['cpu'],p_wall=baseline['clock']['wall'],overP=t['wall']/baseline['clock']['wall'],
      hash=unit['tape'],**stats(rec,a))
def compare(rows,col='saved'):
    arr=[dict(donor=x['donor'],saved=x[col])for x in rows]
    v=[t['saved']for t in arr];j=v.index(min(v));i=v.index(max(v))
    l,u=interval(arr)
    return dict(n=len(v),donors=len({t['donor']for t in arr}),saved=sum(v),avg=rnd(mean(v)),better=sum(x>0 for x in v),
        worse=sum(x<0 for x in v),tie=v.count(0),low=rnd(l),high=rnd(u),worst=min(v),worst_id=rows[j]['rank'],best=max(v),best_id=rows[i]['rank'],
        drop_max=sum(v)-max(0,max(v)),drop_mean=rnd((sum(v)-max(0,max(v)))/(len(v)-int(max(v)>0))))
def total(group,rows,repeat):
    f=lambda k:sum(x[k]for x in rows)
    worst=max(rows+repeat,key=lambda t:t['overP'])
    result=dict(**group,**compare(rows),loss=f('loss'),deaths=f('death'),rescued=sum(r['death']<r['rdeath']for r in rows),
      lost=sum(r['death']>r['rdeath']for r in rows),both_win=sum(not r['death']and not r['rdeath']for r in rows),
      win_saved=sum(r['saved']for r in rows if not r['death']and not r['rdeath']),drink=f('drink'),discard=f('discard'),
      wall_ms=rnd(f('wall')/1e6),cpu_ms=rnd(f('cpu')/1e6),wall_r=rnd(f('wall')/f('r_wall')),cpu_r=rnd(f('cpu')/f('r_cpu')),
      median_ms=median(t['wall']for t in rows)/1e6,maxP=rnd(worst['overP']),peak_id=worst['rank'],peak_wave=worst['wave'],
      repeats=len(repeat),over=sum(x['overP']>20 for x in rows+repeat))
    if group['arm']not in 'Pr':
        result.update({('tie_checks' if k=='tie' else k):f(k)for k in stats_keys()})
    return result
def stats_keys():
    return ['plans','search','choose','requests','signals','added_win','fresh_win','observed','kept','tie','tie_changed',*FIELDS[2:]]
def cross(ids,v,a,b):
    # Positive means moving from a to b helps.
    x=[{**t[a],'saved':t[a]['loss']-t[b]['loss']}for t in v]
    return dict(**ids,old=a,new=b,**compare(x),wall_ratio=rnd(sum(y[b]['wall']for y in v)/sum(y[a]['wall']for y in v)),
        cpu_ratio=rnd(sum(y[b]['cpu']for y in v)/sum(y[a]['cpu']for y in v)),
        both_won_saved=sum(y[a]['loss']-y[b]['loss']for y in v if not y[a]['death']and not y[b]['death']),
        rescued=sum(y[a]['death']>y[b]['death']for y in v),lost=sum(y[a]['death']<y[b]['death']for y in v),
        drink_change=sum(y[b]['drink']-y[a]['drink']for y in v))

def events(label,meta,a,data,proof):
    z=data[a]
    alt={'C':'B','B':'C','U':'L','L':'U','b':'c','c':'b','D':'K'}[a]
    other=data[alt];rows=[]
    for t in proof[a]['tests']:
        i=t['stage'];q=z['quotes'][i]
        c=q['initial'];w=q['winner'];u=q['pool'][w];paths=t['paths']
        v=[[x/(t['n']*1000)for x in col]for col in t['values']]
        scores=[(x+y)/2 for x,y in zip(*v)]
        assert len(scores)==len(paths) and paths[:len(menu(q))]==menu(q)
        ids=list(range(c,len(q['pool'])))
        base=min(scores[:c]);j=min(ids,key=lambda m:scores[m])
        def beats(h):return scores[h]<base
        def both(h):return all(col[h]<min(col[:c])for col in v)
        chosen=w>=c;yes=chosen and beats(w)
        equal=t['ref']
        peer=[];ix=[]
        if equal:
            peer=next(y['pool']for y in other['quotes']if y['key']==q['key'])
            ix=[paths.index(x[:2])for x in peer]
        # Distinct action word as well as distinct paid boundary and pending event.
        identity=lambda x:(x[2],x[3],x[4],x[8],x[9],x[10])
        unseen=[h for h in ids if equal and identity(q['pool'][h])not in {identity(x)for x in peer}]
        strict=bool(unseen and min(scores[h]for h in unseen)<min(scores[h]for h in ix))
        actual=bool(w in unseen and scores[w]<min(scores[h]for h in ix))
        gained=other['loss']-z['loss']
        rows.append(dict(batch=label,room=meta['room'],rank=meta['rank'],stage=i,arm=a,
            signals=len(q['signals']),initial=c,additions=len(ids),fresh=q['fresh'],new=int(q['fresh']>0),improves=int(beats(j)),stable=int(both(j)),
            chosen=int(chosen),chosen_fresh=u[5],good=int(yes),good_new=int(yes and u[5]),keeps=int(yes and both(w)),
            win=int(yes and gained>0),win_new=int(yes and u[5]and gained>0),matched=int(equal),
            unique=int(bool(unseen)),unique_new=int(any(q['pool'][h][5]for h in unseen)),unique_better=int(strict),unique_play=int(actual),
            unique_win=int(actual and gained>0),unique_full=int(actual and gained>0 and u[5]and both(w)),
            missed=int(beats(j)and not yes),mispriced=int(chosen and not beats(w)),flat=int(yes and gained<=0),
            reference=alt,saved=gained,loss=z['loss'],r_gain=data['r']['loss']-z['loss'],
            first=rnd(base),best_added=rnd(scores[j]),selected=rnd(scores[w]),control=rnd(min(scores[h]for h in ix))if ix else '',
            code=word(u),winner=w,step=t['walk'],draw=u[4],turn=u[3]))
    return rows
def run():
    pairs=[];reverse=[];tallies=[];moves=[];checks={};flows=[];relative=[];history=[]
    for label in LABELS:
        lock=load(label+'/lock.json')
        store(DOC/(label.upper()+'-LOCK.json'),lock)
        counts=Counter()
        for i,meta in enumerate(lock['sample'][1:],1):
            path=f'{label}/{i}.gz';z=load(path);proof=load('cold/'+path)
            assert proof['sha']==hashfile(OUT/path)and proof['key']==z['key']==meta['key']
            assert list(z['results'])==list(z['order'])
            if 'repeat'in z:assert list(z['repeat'])==list(z['order'][::-1])
            entry=dict(batch=label,room=meta['room'])
            for wave,dst in [('results',pairs),('repeat',reverse)]:
                if wave not in z:continue
                d=z[wave];audit=proof[wave]
                assert set(d)==set(audit)==set(lock['arms'])
                for a,r in d.items():
                    if wave=='repeat':
                        for k in ('hashes','tape','loss','death','settled','drink'):
                            assert r[k]==z['results'][a][k],(label,i,a,k)
                    dst.append(one(meta,label,r,d['P'],d['r'],wave,audit[a]))
                    counts[wave]+=1;counts['actions']+=len(r['tape'])
                    counts['repriced']+=len(audit[a].get('tests',[]))
                    counts['sides']+=audit[a].get('side')is not None
                    counts['recomputed']+=audit[a].get('calls',{}).get('computed',0)
                    if wave=='results':
                        if a in 'BCbcLUD':
                            moves+=events(label,meta,a,d,audit)
                        if a!='P':
                            history.append(dict(**entry,rank=meta['rank'],arm=a,loss=r['loss'],
                               chain=' / '.join(f'{u} {e} (-{n})'for u,e,n in zip(r['turns'],audit[a]['effects'],r['bills'],strict=True))))
        checks[label]=dict(counts)
    for ids,v in grouped(pairs,['batch','room','arm']):
        r=[y for y in reverse if all(y[k]==val for k,val in ids.items())]
        tallies.append(total(ids,v,r))
    for ids,rows in grouped(pairs,['batch','room']):
        donor=defaultdict(dict)
        for row in rows:donor[row['donor']][row['arm']]=row
        v=list(donor.values());assert len(v)==len(rows)//len(v[0])
        for pair in ['BC','AC','FC','KD','CD','CI','bc','LU','cC','CU','CX','cU','bB','BL','BX']:
            if set(pair).issubset(v[0]):relative.append(cross(ids,v,*pair))
    for ids,rows in grouped(moves,['batch','room','arm']):
        joined=next(t for t in tallies if all(t[k]==v for k,v in ids.items()))
        flow=dict(**ids,plans=joined['plans'],requested=joined['requests'],offered=len(rows))
        for key in list(rows[0])[5:list(rows[0]).index('reference')]:
            flow[key]=sum(t[key]for t in rows)
        flow['unique_games']=len(set(r['rank']for r in rows if r['unique_win']))
        flows.append(flow)
    return checks,{'PAIRS':pairs,'REPEATS':reverse,'RESULTS':tallies,'CONTRAST':relative,'REQUESTS':moves,'FUNNEL':flows,'PLAY':history}
if __name__=='__main__':
    checks,pages=run()
    for n,t in pages.items():print(n,len(t),table(n+'.csv',t))
    print(checks,store(DOC/'COLD.json',checks))
