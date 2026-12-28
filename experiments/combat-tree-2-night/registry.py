"""Registry vs natural entries. Source names at the frozen native pin only."""
from hardships import *
from statistics import mean
# monsters.rs 985-1030,1449-1481 (standard A10, not a daily modifier).
ROOMS={
 120:('132','Sleep','Slow and first attack','slow'),
 121:('90','Attack','Strength after activation','strength'),
 122:('80','Attack','20 HP side cap','cap'),
 123:('150','Attack','75 HP stun','threshold'),
 127:('27..32 x4','MultiAttack Attack Attack Buff','first damaged target gets 7 block','skittish'),
 128:('66..68','StatusCard','host dead and four spawns','spawn'),
 201:('262','Buff','Plow interrupted','plowStop'),
 202:('62..63 x2 +199','Buff Attack Attack','priest dies with living follower','retreat'),
 203:('221','StatusCard','Beckon visible','beckon'),
 204:('233','Sleep','unblocked wake','wake'),
 205:('183','Attack','Slippery consumed','slick'),
 206:('250','Buff','post-revival explosion','blast')}
def tags(k,f,v):
    flags=set()
    def flag(name,when):
        if when:flags.add(name)
    def seen(b):
        if b is None:return
        for c in b['hand']+b['discard']:
            if c['kind']in ('Beckon','Wound','Infection'):flags.add(c['kind'].lower())
    for a in v.get('steps',[]):
        b=f['board']
        f=a['frame'];nb=f.get('board')
        seen(nb)
        x=a['s'][3:]
        m=x[12]
        en=b['enemies']
        first=en[0]
        flag('postFee',a.get('post',0)>0)
        flag('potion',a['detail'].startswith('DrinkPotion'))
        flag('respawn',any(p==0 and q>0 for p,q in f['paid']))
        if k==120:flag('slow',x[65]>0 and a['detail'].startswith('PlayCard'))
        if k==121:flag('strength',x[13]>0)
        if k==122:flag('cap',x[64]==1)
        if k==123:
            flag('threshold',m==2)
            flag('at75',m==2 and x[0]==75)
            flag('scream',x[16]==99)
        if k==127:
            flag('skittish',any(e['block']>0 for e in en))
            flag('slot4',a['detail'].endswith('Some(3) }'))
        if k==128:
            flag('spawn',len(en)==5 and not first['hp'])
            flag('remap',len(en)==5 and a['detail'].endswith('Some(4) }'))
            flag('inside',a['a']==0 and m<2 and nb and len(nb['enemies'])==5)
        if k==201:
            flag('wide',x[374]>0)
            flag('plowStop',m==2)
            flag('ringing',x[375]!=0)
            flag('at160',m==2 and x[0]==160)
        if k==202:
            # Terminal frame no longer displays actors. Single-target lethal only.
            flag('retreat',not nb and f['settled'] and max(x[:2]) and a['detail'].endswith('Some(2) }') and a['a']!=0)
            flag('cycle',m>=4)
        if k==203:flag('intangible',x[379]>0)
        if k==204:
            flag('wake',m==3)
            flag('drained',x[380]>0)
            flag('negative',x[380]>min(x[17],x[32]))
        if k==205:
            flag('slick',x[378]<9)
            flag('depleted',x[378]==0)
        if k==206:
            flag('revived',m==6)
            flag('blast',m==7 and a['a']==0 and not nb)
    return flags
def registry(run,title,arms):
    rooms={};rows=[];w=env()
    for key,r in fresh().items():
        p=r['prefix'];f=r['frame'];b=f['board'];es=b['enemies']
        ids=w.math5.ids(b)
        i=w.math5.FOES[ids]
        bound,initial,feature,trigger=ROOMS[i]
        assert ' '.join(e['intent']for e in es)==initial,(key,initial,es)
        assert (i==127 and len(es)==4 and all(27<=e['max_hp']<=32 for e in es)
             or i==128 and es[0]['max_hp']in (66,67,68)
             or i==202 and sorted(e['max_hp'] for e in es)==[62,63,199]
             or bound.isdigit() and int(bound)==es[0]['max_hp'] and len(es)==1)
        rooms[i]=dict(room=p['room'],enc=p['enc'],enemy=i,species=' '.join(ids),max_hp=bound,intent=initial,mechanism=feature,check=trigger)
        for arm in arms:
            path=OUT/run/(key+'-'+arm+'.gz')
            if not path.exists():raise ValueError((key,arm))
            if run=='survey' and key=='30_4' and arm=='D1' and title!='SCAN':
                path=OUT/'resume'/'30_4-D1.gz'
            v=get(path);steps=v.get('steps',[]);calls=v.get('calls',[])
            flags=tags(i,f,v)
            if v['ok']:
                assert v['paid']==sum(a['paid'] for a in steps)
                assert all(0<a['num']<=a['den'] for a in steps)
                assert all(a['s'][123]>0 for a in steps)
            rows.append(dict(key=key,donor=r['donor'],room=p['room'],enc=p['enc'],enemy=i,arm=arm,
                encode=int('initial'in v),bound=int(v.get('bound',False)),first=int(bool(calls)),steps=len(steps),
                calls=len(calls),rollbacks=sum(c['d']['failed']!=0 for c in calls),paid=v.get('paid',''),
                native=int(v['ok']),win=int(v.get('won',False)),death=int(v['ok']and not v['won']),delegated=0,
                drink=sum(a['detail'].startswith('DrinkPotion')for a in steps),trigger=int(trigger in flags),
                features='|'.join(sorted(flags)),failure=v.get('error','')[:120]))
    table(title+'-TRACES.csv',rows)
    catalog=[]
    for i in sorted(rooms):
        for arm in arms:
            sub=[v for v in rows if v['enemy']==i and v['arm']==arm]
            group=dict(rooms[i],arm=arm,N=len(sub))
            group.update({j:sum(v[j]for v in sub) for j in ['encode','bound','first','trigger','native','win','death','delegated','calls','rollbacks','drink']})
            group['confirmed']=sum(v['trigger']*v['native'] for v in sub)
            catalog.append(group)
    table(title+'-ROOMS.csv',catalog)
    for a in arms:
        for k in ['Elite','Boss']:
            sub=[v for v in rows if v['room']==k and v['arm']==a]
            print(a,k,len(sub),{j:sum(v[j]for v in sub)for j in ['encode','bound','first','trigger','native','win','death','calls','rollbacks']})
    print('late',[(r['key'],r['arm'],r['failure'][:35])for r in rows if not r['native']and r['bound']])
if __name__=='__main__':registry(sys.argv[1],sys.argv[2],sys.argv[3:])
