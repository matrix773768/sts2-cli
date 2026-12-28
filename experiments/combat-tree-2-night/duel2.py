"""Dueling rival budgets. Development cohorts only."""
from pricecheck import *
from coldframe import receipt,audit,prior
from hardpairs import paired
import highbank
TAG52='v52'
PILOT=['48_7','59_7']
def candidates(room):
    b=lineup(room)['Press']
    result={'Rotate':lineup(room)['Rotate']}
    for name,k in [('Open',0),('Pair',256),('Drift',512),('Delay',1024),('DelayPair',1280),('Joint',1536)]:
        result[name]=replace(b,por=b.por+k*1000)
    return result
def unlocked():
    v=fresh(range(0,64));qu=set(get('north/lock.json')['quarantine'])|set(get('south/lock.json')['quarantine'])
    return {k:r for k,r in v.items()if k not in qu}
def trial(keys,names,dst,tag=TAG52,choice=candidates,adapter=prepare,script='duel2'):
    fam=unlocked()
    ready58()
    names=names.split(',')
    arms={room:{a:asdict(choice(room)[a])for a in names}for room in ['Elite','Boss']}
    keep(dst+'/lock.json',dict(keys=keys,arms=arms,order=names,tag=tag,code=pin(HOME/(script+'.py')),engine=pin(executable(tag)),
        public={k:fam[k]['public']for k in keys},scope='Post-transfer development. All reached room types accounted separately. No replacement.'))
    with service(tag)as h,observe(tag)as u,closing(Life())as pr:
        for i,k in enumerate(keys):
            r=fam[k];j=i%len(names)
            for a in names[j:]+names[:j]:
                f=OUT/dst/(k+'-'+a+'.gz')
                if f.is_file():continue
                guard()
                v=live(h,pr,u,tag,r,a,Setup(**arms[r['prefix']['room']][a]),entry=adapter)
                save(f,v)
                print(k,a,v.get('won'),v.get('paid'),round(v['whole']/1e6),v.get('error','')[:100],flush=True)
                assert all(p.poll()is None for p in (h,pr.p,u.p))
def pilot():trial(PILOT,','.join(candidates('Boss')),'duel-open')
def dev():trial(highbank.select(),'Open,Pair,Drift','duel-group')
def log(dst='duel-open',label='DUEL-OPEN',left='Open'):
    info=get(dst+'/lock.json');fam=unlocked();rows=[];pairs=[]
    with closing(Life())as f:
        for k in info['keys']:
            r=fam[k];room=r['prefix']['room']
            for a in info['order']:
                v=get(dst+'/'+k+'-'+a+'.gz')
                row=dict(key=k,donor=r['donor'],enemy=r['prefix']['enc'],arm=a,room=room,ok=int(v['ok']),error=v.get('error','')[:110],ms=v['whole']/1e6,
                    win='',paid='',drink='',settled='',commands='',decisions='',equals='')
                if v['ok']:
                    frames=f(**receipt(r,v),actions=[x['index']for x in v['steps']],history=True)
                    prior(frames[0]);z=audit(v,r['frame']|v['facts'],frames)
                    old=get(dst+'/'+k+'-'+left.split(',')[0]+'.gz')
                    row.update(win=z['wins'],paid=z['paid'],drink=z['drink'],settled=v['settled'],commands=z['commands'],decisions=z['decisions'],
                         equals=int(v['steps']==old.get('steps')))
                rows.append(row)
    for room in ['Elite','Boss']:
        group=[q for q in rows if q['room']==room and q['ok']]
        if not group:continue
        for a in info['order']:
            z=[v for v in group if v['arm']==a]
            if not z:continue
            print(room,a,len(z),sum(v['win']for v in z),sum(v['equals']for v in z),round(fmean(v['ms']for v in z)))
            for ref in left.split(','):
                if a==ref:continue
                base={v['key']:v for v in group if v['arm']==ref}
                cases=[(base[v['key']],v) for v in z if v['key']in base]
                if not cases:continue
                data=[dict(donor=x['donor'],**{k+side:t[k]for side,t in [('_l',x),('_r',y)] for k in ('win','paid','drink','settled')})for x,y in cases]
                pairs+=paired(dict(room=room,left=ref,right=a,total_pairs=len(cases),rescued=sum(x['win']<y['win']for x,y in cases),
                            lost=sum(x['win']>y['win']for x,y in cases),both_dead=sum(x['win']==y['win']==0 for x,y in cases)),data)
    table(label+'.csv',rows)
    if pairs:table(label+'-PAIRS.csv',pairs)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
