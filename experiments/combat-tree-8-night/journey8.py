"""Readback and donor-paired accounting. Preserve every scheduled trajectory and first interruption."""
from natural8 import tickets,ticket
from blind8 import *
from pairs8 import ci,flat,pct
from itertools import zip_longest
from post8 import report as publish,receipt as save,score_manifest,check_light
def check(i,arm,ref,x,config=None):
    a=x['result'];w=a['world'];m=w['act2_milestones'];valid=a['valid'];s=w['status']
    assert w['world']==ref['seed']and s==a['status']and w['steps']==len(w['tape'])
    assert x['arm']==arm and x['i']==i and x['donor']==sha(ref['master'].encode())[:16]
    if valid:
        p=a['proof'];q=p['boundary']
        assert p['actual']and p['outside']and q['steps']==w['steps']
        assert q['end']==w['ov_end']and q['milestones']==m and q['death']==(s=='Death')
        assert s in ('Boss2Clear','Death')and bool(m['boss2'])==(s=='Boss2Clear')
        assert len(w['settled'])==len(w['ov_fights'])
    if arm=='P':
        assert 'fights'not in a and a['verification']==('FULL'if valid else'FULL-prefix')
    else:
        if config is not None:assert a['cfg']==config
        assert len(a['fights'])==len(w['ov_fights'])
    stats=Counter();log=[]
    for j,e in enumerate(w['ov_fights']):
        off=e['step'];b=e['entry'];c=str(b['act'])+e['room']
        assert b['ascension']==10
        h=None if arm=='P'else a['fights'][j]['result']
        if h:assert a['fights'][j]['offset']==off
        place='P2'if not h else('GAP'if'gap'in h else'E58'if'math'in h else'native')
        stats[place]+=1
        if b['act']==2:stats['act2']+=1
        if j>=len(w['settled']):
            assert not valid
            continue
        r=w['settled'][j];t=[y[1]for y in r['actions']]
        # The outer snapshot precedes start-of-combat hooks (including Blood Vial).
        assert off==r['entry_step']and e['enc']==r['enc']
        if h:assert r['entry']==h['entry']['first']['board']['hp']
        assert t==w['tape'][off:off+len(t)]and [y[0]for y in r['actions']]==list(range(off,off+len(t)))
        assert (r['hp']>0)==r['win']
        if h:
            assert 'gap'not in h and t==[y['a']for y in h['rows']]
            assert r['hp']==h['hp']and r['potions']==h['drinks']and r['win']==h['won']
            fees=[sum(max(0,k-l)for k,l in y['paid'])for y in h['rows']]
            assert sum(fees)==h['paid']
            if 'math'in h:
                o=h['math']
                assert t==o['tape']and not o['off']and fees==o['paid']and len(t)==len(o['law'])
                assert all(0<num<=den for num,den in o['law'])
            stats['paid']+=h['paid']
        stats['drink']+=r['potions']
        log.append(dict(i=i,arm=arm,j=j+1,cell=c,floor=e['floor'],enc=e['enc'],step=off,route=place,
            outer_hp=b['hp'],entry=r['entry'],start_delta=r['entry']-b['hp'],hp=r['hp'],won=int(r['win']),drink=r['potions'],paid=h['paid']if h else'',
            gold=b['gold'],deck=len(b['deck']),relics=len(b['relics']),belt=len(b['potions']),actions=len(t),
            move_sha256=sha(raw(t))))
    for q in a['event_choices']:
        assert q['mode']=='native_fixed_blind_sweep'and w['tape'][q['step']]==q['native']
    end=w.get('ov_end')or{}
    err=next((e['result']['gap']for e in a.get('fights',[])if 'gap'in e['result']),s if not valid else'')
    last=w['ov_fights'][-1]if w['ov_fights']else{}
    data=dict(n=len(w['ov_fights']),clear1=int(bool(m['boss1'])),entered2=int(bool(stats['act2'])),battles2=stats['act2'],
            reach2=int(any(t['entry']['act']==2 and t['room']=='Boss'for t in w['ov_fights'])),clear2=int(valid and s=='Boss2Clear'),
            status=s,completed=int(valid),death=int(valid and s=='Death'),gap=err,steps=w['steps'],outer_event=len(a['event_choices']),
            last=last.get('enc',''),floor=end.get('floor',''),end_hp=end.get('hp',''),drink=stats['drink'],math=stats['E58'],native=stats['native'],
            paid=stats['paid']if arm!='P'else'',online_ms=round(a['online']['wall']/1e6,3),cpu_ms=round(a['online']['cpu']/1e6,3),
            post_ms=round((a['complete']['wall']-a['online']['wall'])/1e6,3),tape_sha256=sha(raw(w['tape'])))
    if valid and arm!='P':assert data['n']==data['math']+data['native']==len(log)
    assert x['count']['boss2']==bool(data['reach2'])and x['count']['n']==data['n']
    return data,log
def demo(key):
    seq=registry('dev')
    for f in sorted((OUT/'live_check'/key).glob('*/*.gz')):
        x=read(f);i=x['i']
        v,_=check(i,x['arm'],seq[i],x)
        info(key,i,x['arm'],v['n'],v['clear1'],v['reach2'],v['clear2'])
def report():
    f=locked();seq=registry('natural');pin=digest(OUT/'freeze.json')
    summary=[];rows=[];trajectories=[];gaps=[];tapes={};hard=[]
    for i in range(f['natural']):
        for a in tickets(f,i):
            path=OUT/ticket(a,i);sig=digest(path)if path.exists()else''
            x=read(path)if sig else{}
            if x:
                issue=get(f'issued/natural/{a}/{i:04}.json')
                assert issue['pin']==pin and issue['i']==i and issue['arm']==a
            base=dict(i=i,arm=a,donor=sha(seq[i]['master'].encode())[:16],receipt=sig)
            if 'result'in x:
                if a!='P':assert x['result']['version']==f['tag']
                scores,run=check(i,a,seq[i],x,f['natural_config'][a]);z=dict(base,**scores)
                trajectories.extend(run)
                tapes[i,a]=x['result']['world']['tape']
                if not z['completed']:gaps.append(z)
                rows.append(z)
            else:
                reason='error'if'error'in x else'interrupted'if x else'missing'
                hard.append(dict(base,status=reason,gap=reason))
    keys=rows[0].keys()
    for r in hard:
        r={k:r.get(k,0 if k in ('completed','death','n','clear1','entered2','reach2','clear2','battles2','outer_event','math','native')else'')for k in keys}
        rows.append(r);gaps.append(r)
    rows.sort(key=lambda z:(z['i'],z['arm']))
    for a in f['natural_order']:
        data=[z for z in rows if z['arm']==a];n=len(data)
        assert n==(f['natural_event_count']if a=='K'else 128)
        for cap in (8,32,64,128):
            if cap>n:continue
            u=data[:cap];good=[z for z in u if z['completed']]
            totals={k:sum(z[k]for z in u)for k in ('completed','death','n','clear1','entered2','battles2','reach2','clear2','outer_event','math','native')}
            assert totals['death']+totals['clear2']==len(good)
            ms=[z['online_ms']for z in u if z['online_ms']!='']
            out=dict(arm=a,assigned=cap,unresolved=cap-len(good),**totals,
                lower=totals['clear2']/cap,upper=(totals['clear2']+cap-len(good))/cap,
                ms=round(mean(ms),2)if ms else'',p95=pct(ms),maximum=max(ms,default=0),
                cpu_ms=round(mean(z['cpu_ms']for z in u if z['online_ms']!=''),2)if ms else'',
                post_ms=round(mean(z['post_ms']for z in u if z['online_ms']!=''),2)if ms else'')
            summary.append(out)
            if cap==n:info('final trajectory',out)
    pairs=[]
    mm={(z['i'],z['arm']):z for z in rows}
    for a,b in [('T','P'),('K','T'),('K','P')]:
        n=f['natural_event_count']if a=='K'else 128
        if not n:continue
        fields=['clear1','entered2','reach2','clear2','n','online_ms']
        by=[];both=earned=lost=0
        for j in range(n):
            x=mm[j,a];y=mm[j,b];assert x['donor']==y['donor']
            if not x['completed']or not y['completed']:continue
            by.append((x['donor'],[x[k]-y[k]for k in fields]))
            both+=x['clear2']and y['clear2']
            earned+=x['clear2']>y['clear2'];lost+=x['clear2']<y['clear2']
        if by:
            diff=sum(mm[j,a]['clear2']-mm[j,b]['clear2']for j in range(n))
            q=dict(test=a,control=b,assigned=n,matched=len(by),rescued=earned,lost=lost,both=both,neither=len(by)-earned-lost-both,
                min_all=(diff-sum(1-mm[j,b]['completed']for j in range(n)))/n,
                max_all=(diff+sum(1-mm[j,a]['completed']for j in range(n)))/n,**flat(fields,ci(by)))
            pairs.append(q)
            info(a,b,'net',earned,lost,q['clear2'],q['clear2_lo'],q['clear2_hi'])
    publish('NATURAL.csv',rows);publish('MISSIONS.csv',summary);publish('TRAJECTORY_PAIRS.csv',pairs)
    publish('NATURAL_GAPS.csv',gaps or (','.join(keys)+'\n'))
    save('review/natural-fights.gz',orjson.dumps(trajectories))
    for a in ['T','K']:
        choices=[z for z in rows if z['arm']==a and z['completed']]
        if choices:
            pick=max(choices,key=lambda z:(z['clear2'],0 if z['clear2']else z['floor'],-z['i']))
            info('replay',a,pick['i'],pick['clear2'],pick['n'])
            publish('REPLAY_'+a+'.csv',[z for z in trajectories if z['arm']==a and z['i']==pick['i']])
if __name__=='__main__':
    if sys.argv[1]=='demo':demo(sys.argv[2])
    elif sys.argv[1]=='report':report()
    else:raise ValueError('stage')
