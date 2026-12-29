"""Post hoc analysis of public end-turn snapshots. No policy run and no access to unresolved futures."""
from book8 import *
from post8 import report,receipt
def val(powers,name):
    return next((value for k,value in powers if k==name),0)
def occupied(b):
    return any('Wriggler'in y['kind']for y in b['enemies'])
def proxy(b):
    # Mirror only the non-sentinel Phrog branch of tactics8::tail / threat8::unresolved.
    es=[e for e in b['enemies']if e['hp']>0]
    assert all(max(e['hp'],e['max_hp'])<1000 and not val(e['powers'],'SteamEruption')for e in es)
    pow=lambda name:val(b['powers'],name)
    hp=sum(e['hp']for e in es)
    screen=sum((t:=e['attack'])[0]*t[1] for e in es if e['attack'])
    tempo=sum(pow(name)*mass for name,mass in {'Strength':1.45,'Dexterity':1.3,'PlatedArmor':.66,'Metallicize':1.6,
        'Barricade':2.,'FeelNoPain':1.2,'DarkEmbrace':2.,'Corruption':3.,'Rage':1.2,
        'Buffer':4.,'Stampede':5.5,'Inferno':1.1}.items())
    tempo+=min(pow('DemonForm'),3)*4-min(pow('Weak'),2)*1.4-min(pow('Frail'),2)*1.6-min(pow('Vulnerable'),2)*2
    tempo=max(-15.,min(35.,tempo))
    other=sum(.9*val(e['powers'],'Strength')-1.7*min(val(e['powers'],'Weak'),2)
              -1.65*min(val(e['powers'],'Vulnerable'),2)+.12*max(0,e['block'])for e in es)
    scale=max(.03,min(1.9,hp/85))
    burden=max(0,hp*.292+5.6*max(0,len(es)-1)+min(1,scale)*other-scale*tempo+.32*max(0,screen-b['block']-7))
    rough=min(180,burden)+.45*max(0,burden-b['hp'])
    recover=min(6,b['max_hp']-b['hp']+rough)if any(v[0]=='BurningBlood'for v in b['relics'])else 0
    return hp,len(es),rough-recover
def primary():
    plan=get('reprices/primary/plan.json');cases=table(DOC/'FIXED_CASES.csv');events=[]
    for i,r in enumerate(plan['rows']):
        if r['pick']=='hash':continue
        actual={}
        for a in ('T','K'):
            z=get('fixed/'+a+'/'+r['slotid']+'.gz')['result']
            step=r['step'];q=z['rows'][step]['s']
            assert q['menus']==r['menus']
            i0=r['i'];j0=r['j']
            sel=q['winner'];assert sel==(i0 if a=='T'else j0)
            moves=z['rows'][step:step+len(q['menus'][sel])]
            names=[(e.get('card')or{}).get('kind',e['op'])for e in moves]
            changes=[(e['t'],e['op'])for e in z['rows']if e['op'].startswith('DrinkPotion')]
            b=next(e for k,e in q['evidence']if k==sel)
            actual[a]=dict(slot=r['slotid'],pick=r['pick'],arm=a,root_step=step,turn=r['turn'],hp=r['hp'],
              path=' / '.join(names),potions=' / '.join(z['entry']['first']['board']['potions']),
              drinking_turns=' / '.join(str(k)for k,_ in changes),pre_u=round(q['q'][i0][2],4),
              pre_k=round(q['q'][j0][2],4),post_u=round(q['q'][i0][3],4),post_k=round(q['q'][j0][3],4),
              samples=q['n'],phase=b['sum'][3],attack=b['sum'][0],kill=b['sum'][2],settled=z['settled'],paid=z['paid'])
            events.append(actual[a])
    report('CASE_PRICES.csv',events)
def run():
    f=locked();observed=[];points=[];meta=[];per_pair=[]
    paths=get('work/paths2.gz')
    ids=[d for d in entries()if d.get('enc')=='PHROG_PARASITE_ELITE']
    assert len(ids)==64
    for d in ids:
        slot=d['id'];moves={}
        for a in ('P','T','K','R'):
            v=get(arm_file(d,a));assert v['status']=='FULL';z=v['result']
            b=z['proof'].get('binding',z['proof'].get('settlement'))
            boards=[x[1]for x in b['cs']]
            first=next((i for i,x in enumerate(boards)if occupied(x)),None)
            arms=[r['s']for r in z.get('rows',[])if 'winner'in r['s']]
            early=[x['turn']for x in boards if not occupied(x)and sum(max(e['hp'],0)for e in x['enemies'])<=15]
            item=dict(slot=slot,donor=d['donor'],arm=a,won=int(z['won']),hp=z['settled'],paid=z['paid'],drink=z['drink'],
              first_wave=boards[first]['turn']if first is not None else'',end_turns=len(boards),low_hp_turns=len(early),
              menu=len(arms),event_scenarios=sum(q['n']for q in arms),phase_top=sum(q['evidence'][0][1]['sum'][3]for q in arms),
              cap=sum(q['count'][0]>=160 for q in arms))
            observed.append(item);moves[a]=item
            for last,t in zip(boards,boards[1:]):
                if occupied(last):continue
                old,n,price=proxy(last);new,k,after=proxy(t)
                p=dict(slot=slot,arm=a,turn=last['turn'],transition=int(occupied(t)),old_alive=n,new_alive=k,enemy_hp=old,
                    next_hp=new,player=last['hp'],after_player=t['hp'],price=round(price,5),next_price=round(after,5),
                    step_loss=last['hp']-t['hp'],jump=round(after-price,5),change=round(after-price+last['hp']-t['hp'],5))
                points.append(p)
        a,b=moves['T'],moves['P']
        why=next(r for r in paths['diff']if r['slot']==slot and r['test']=='T'and r['baseline']=='P')
        per_pair.append(dict(slot=slot,p_wave=b['first_wave'],t_wave=a['first_wave'],p_hp=b['hp'],t_hp=a['hp'],lost=why['lost'],
           category=why['difference'],step=why['step'],native=why['x'],reference=why['y']))
    for a in ('P','T','K','R'):
        w=[x for x in observed if x['arm']==a]
        data=[r for r in points if r['arm']==a]
        pre=[r for r in data if not r['transition']]
        post=[r for r in data if r['transition']]
        vals=[x['first_wave']for x in w if x['first_wave']!='']
        z=dict(arm=a,won=sum(t['won']for t in w),wave=len(vals),median=median(vals),by5=sum(k<=5 for k in vals),by6=sum(k<=6 for k in vals),
            before_death=sum(t['first_wave']==''and not t['won']for t in w),low_turns=sum(t['low_hp_turns']for t in w),
            menus=sum(t['menu']for t in w),caps=sum(t['cap']for t in w),pre_n=len(pre),wave_n=len(post),
            before=round(mean(t['price']for t in post),3),after=round(mean(t['next_price']for t in post),3),
            jump=round(mean(t['jump']for t in post),3),no_wave=round(mean(t['jump']for t in pre),3),
            high=sum(t['jump']>10 for t in post),delta=round(mean(t['change']for t in post),3))
        meta.append(z);info('Phrog',z)
    info('losses',Counter(x['category']for x in per_pair if x['lost']))
    report('PHROG.csv',meta);report('PHROG_PAIRS.csv',per_pair)
    receipt('work/phase.gz',orjson.dumps(dict(snapshots=points,fights=observed)))
    primary()
if __name__=='__main__':run()
