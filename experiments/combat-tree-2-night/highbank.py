"""Finite-domain scheduling and public-leaf experiments. Development only."""
from human2 import *
from hardpairs import paired
from clust2 import boot
def prototypes():
    return {name:land(leaf,c,depth,3,group,m)for name,c,leaf,group,m,depth in [
         ('E36',36000,3,9,40,7),('E100',100000,3,9,40,7),('E240',240000,3,9,40,7),
         ('Direct',100000,3,4,40,7),('Risk',100000,4,9,40,7),('Slim',100000,3,9,25,7)]}
def select():
    return list(dict.fromkeys(subjects()+['0_2','30_4','20_7','3_6','23_7','5_8','28_5','4_10','24_5','17_5','10_6']))
def bill(keys):
    f=fresh();projector()
    import gates8
    assert not screen(f)
    with human()as info,closing(gates8.Probe('g3'))as probe:
        agent=Reference(*info)
        for k in keys:
            dest=f'natural-price/{k}.gz'
            if (OUT/dest).is_file():continue
            guard()
            r=f[k]
            v=agent.battle(r)
            v.update(inspect(r,v,probe))
            save(dest,v)
            print(k,'P',v['paid'],v['won'],flush=True)
def start(tag='v30',folder='season'):
    keys=select()
    bill(keys)
    suite(prototypes(),tag,folder,keys,entry=gate26)
def compare(src='season',label='SEASON'):
    spec=get(src+'/lock.json')
    cohort=fresh();data=[];summary=[]
    names=['P','Leaf','Tree']+list(spec['arms'])
    for k in spec['keys']:
        p=cohort[k]['prefix']
        z=dict(key=k,donor=cohort[k]['donor'],room=p['room'],enemy=p['enc'])
        for a in names:
            dest='natural-price/'+k+'.gz'if a=='P'else ('across'if a in ['Leaf','Tree']else src)+'/'+k+'-'+a+'.gz'
            row=get(dest)
            if 'drink'in row:drinks=row['drink']
            else:drinks=sum(q['detail'].startswith('DrinkPotion')for q in row.get('steps',[]))
            data.append(dict(z,arm=a,ok=int(row['ok']),error=row.get('error','')[:160],win=int(row.get('won',False)),
                         paid=row.get('paid',''),settled=row.get('settled',''),drink=drinks,ms=row['whole']/1e6))
        print(k,*[(str(r['paid'])if r['win']else ('x'+str(r['paid'])if r['ok']else 'N'))for r in data[-len(names):]])
    for room in ('Elite','Boss'):
        for ref in ['P','Tree']:
            for arm in names:
                ix={a:{z['key']:z for z in data if z['arm']==a and z['room']==room and z['ok']}for a in (arm,ref)}
                rows=[dict(donor=z['donor'],**{n+t:y[n]for t,y in [('_l',z),('_r',ix[arm][k])]for n in ['win','drink','paid','settled']})
                      for k,z in ix[ref].items()if k in ix[arm]]
                r=paired(dict(room=room,left=ref,right=arm),rows)
                if ref=='Tree':print(room,arm,len(rows),sum(z['win_r']for z in rows),round(r[2]['gain'],2)if len(r)>2 else '-')
                summary.extend(r)
    table(label+'.csv',data);table(label+'-PAIRS.csv',summary)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
