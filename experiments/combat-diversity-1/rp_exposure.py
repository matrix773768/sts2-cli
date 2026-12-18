"""Post-hoc context audit on existing FULL fights only. No outcome-based reweighting."""
from cd import *
from concurrent.futures import ProcessPoolExecutor
import gc
def section(p):
    safe(True);out=[];detail=[]
    for r in load(p)['rows']:
        if r['status']!='FULL':continue
        x=load(r['bundle']);w=x['answer']['world'];f=w['settled'][0];o=x['pre']['opening'];e=x['pre']['entry']
        rows=x['trace']['rows'];drinks=[j for j,y in enumerate(rows) if y['name'].startswith('DrinkPotion')]
        if r['arm']!='original':
            assert len(e['potions'])==0 and e['hp']==64 and e['max']==80 and e['gold']==99
            assert e['relics']==[['BurningBlood',None]] and e['belt']==2
            assert r['encounter']=='KAISER_CRAB_BOSS'
            assert len(drinks)==r['potions']
        for label in ('exhaust','block'):
            ms=r['metrics'][label]
            if not ms['pair']:continue
            pairs=r['pairs'][label];l={k for k,_ in pairs};u={k for _,k in pairs}
            manual=set();auto=set();triggers=Counter()
            for ev in [ev for row in rows for ev in row['events']]:
                q=ev.split();name=q[0]
                if name=='manual':manual.add(q[1])
                if name=='auto':auto.add(q[1])
                if name in ('slam','ash','jug','keep','feel','dark'):triggers[name]+=1
            info=dict(unit=r['unit'],tag=label,loss=ms['loss'],provider=bool(manual&l),receiver=bool(manual&u),
                    automatic=bool(auto&(l|u)),same_class=ms['broad_effect'],strict=ms['strict'],
                    zero_slam=r['miss'].get('zero_slam',0),zero_ash=r['miss'].get('zero_ash',0),ticks=triggers)
            detail.append(info)
        cs=[b['hp'] for t,b in f['cs']]
        out.append(dict(unit=r['unit'],arm=r['arm'],key=r['key'],boss=r['encounter'],win=r['win'],hp=r['hp'],entry=r['entry'],
                   maxhp=o['max_hp'],energy=o['max_energy'],relics=len(e['relics']),potions=len(e['potions']),used=r['potions'],
                   turn=r['turns'],C=r['C'],first=cs[0] if cs else None,last=cs[-1] if cs else None,
                   enemies=sum(b['max_hp'] for b in o['enemies']),strict=r['metrics']['union']['hit'],
                   broad=r['metrics']['union']['broad']))
    return out,detail
def profile(k,data):
    q=list(data)
    def avg(name):
        nums=[v[name] for v in q if v[name]!=None]
        return sum(nums)/len(nums) if nums else None
    return dict(subset=k,n=len(q),wins=sum(v['win'] for v in q),terminal_sum=sum(v['hp'] for v in q),
        mean_entry=avg('entry'),mean_max=avg('maxhp'),mean_relics=avg('relics'),mean_potions=avg('potions'),
        used=sum(v['used'] for v in q),mean_energy=avg('energy'),mean_enemy_max=avg('enemies'),
        mean_C=avg('C'),total_C=sum(v['C'] for v in q),first_C_HP=avg('first'),last_C_HP=avg('last'),
        death_by_turn=dict(Counter(v['turn'] for v in q if not v['win'])),strict=sum(v['strict'] for v in q),
        broad=sum(v['broad'] for v in q),visible=sum(v['visible'] for v in q))
def main():
    safe(True);all_rows={};details=[]
    with ProcessPoolExecutor(4,initializer=gc.disable) as pool:
        for j,(records,loss) in enumerate(pool.map(section,read(Z/'evidence.json')['blocks'])):
            if j%100==0:print(j,len(all_rows),flush=True)
            for r in records:all_rows[r['unit']]=r
            details.extend(loss)
    assert len(all_rows)==read(Z/'main/verified.json')['stats']['full']
    panels=read(Z/'tables.json')['panels'];data=list(all_rows.values())
    visible={r['unit'] for r in obj(Z/'features.json.gz')['data'] if r['state']=='strict' and r['visible']}
    for r in data:r['visible']=int(r['unit'] in visible)
    output=[profile('all_standard',[r for r in data if r['arm']!='original'])]
    loss_rows=[]
    for label,ids in panels.items():
        keys=set(ids)
        for tag in FOCUS:
            pair=[x for x in details if x['unit'] in keys and x['tag']==tag]
            matched=[x for x in pair if x['loss']=='not_both_played']
            nolink=[x for x in pair if x['loss']=='both_used_no_link']
            loss_rows.append(dict(panel=label,tag=tag,pair=len(pair),legal_unused=len(matched),
                neither=sum(not(x['provider'] or x['receiver']) for x in matched),
                provider_only=sum(x['provider'] and not x['receiver'] for x in matched),
                receiver_only=sum(not x['provider'] and x['receiver'] for x in matched),
                no_link=len(nolink),zero_slam=sum(x['zero_slam']>0 for x in nolink),
                zero_ash=sum(x['zero_ash']>0 for x in nolink),broad=sum(x['same_class'] for x in nolink)))
    for boss in sorted({r['boss'] for r in data}):
        group=[r for r in data if r['arm']=='original' and r['boss']==boss]
        keys={y['key'] for y in group}
        twin=[r for r in data if r['arm']=='natural' and r['key'] in keys];assert len(twin)==len(group)
        output.extend([profile('original_'+boss,group),profile('standard_'+boss,twin)])
    table('contexts.csv',output);table('unused.csv',loss_rows)
    print(output[0],put(Z/'context.json.gz',dict(rows=data,detail=details,source=pin(Z/'evidence.json'))))
if __name__=='__main__':main()
