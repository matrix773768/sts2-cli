"""Legal witnesses for all 500 offers. Rows with extra outcomes are conditional,
paired diagnostics. No claim of full mechanism coverage or independent donors."""
from teacher8 import *
import re
def board(x):
    b=x['board']
    en=[u for u in b['enemies']if u['hp']>0]
    return dict(hp=b['hp'],turn=b['turn'],energy=b['energy'],block=b['block'],power=b['powers'],potions=b['potions'],
      enemies=[(u['kind'],u['hp'],u['attack'],u['powers'])for u in en],
      top=[(c['kind'],c['level'])for c in b['top']],bag=sum(n for c,n in b['bag']),
      bottom=len(b['bottom']),discard=len(b['discard']),hand=[(c['kind'],c['level'],c['cost'])for c in b['hand']],
      stock=h.sig([b[t]for t in ('top','bag','bottom','discard','exhaust')]))
def describe(f,k):
    a=f['detail'][k];m=re.search(r'hand_idx: (\d+)',a)
    if m:
        c=f['board']['hand'][int(m[1])]
        return c['kind']+('+'if c['level']else '')+('>'+a.split('Some(')[1].split(')')[0] if 'Some('in a else '')
    if a.startswith(('DiscardPotion','DrinkPotion')):
        j=int(re.search('potion_slot: (\\d+)',a)[1])
        return a.split()[0]+'-'+str(f['board']['potions'][j]if j<len(f['board']['potions'])else j)
    return a.split()[0]
def paid(frame):return sum(max(0,u-v)for u,v in frame.get('paid',[]))
def process(ob,m,b):
    o=m['o'];idx=o['n'];j=o['step']
    path=W/'witness'/f'{idx}.gz'
    if path.exists():return get(path)
    root=get(W/'observed/T'/f'{idx}.gz')['base']
    sample=get(W/'paired/T'/f'{idx}.gz')
    proof=[];traces=[];out=[]
    log0=get(W/'measure/Plan'/(o['id']+'.gz'))['doc']['result']['world']['search_log']
    l=next(x for x in log0 if x['step']==j)
    barriers=[r['prefix']+[r['reveal_action']]for r in l['prefixes']if r.get('event')]
    for k in o['ix']:
        t=o['words'][k];ticket=766816000000000+idx
        assert not any(len(e)<len(t)and t[:len(e)]==e for e in barriers)
        frames=paired(ob,b,o['prefix']+t,j,ticket)[j:]
        assert frames[0]['board']==root['board'] and [x['index']for x in frames[1:]]==t
        proof.append(frames)
        move=[describe(f,i)for f,i in zip(frames,t)]
        out.append(dict(n=idx,i=k,path=' '.join(move),first=move[0],paid=sum(map(paid,frames[1:])),
           end=board(frames[-1])if 'board'in frames[-1]else dict(settled=frames[-1]['settled'])))
    if m['best']['full']!=o['base']:
        for x in sample['trials']:
            if x['a']not in (o['base'],m['best']['full']):continue
            t=x['tape'];f=paired(ob,b,o['prefix']+t,j,x['key'])[j:]
            assert f[-1]['settled']==x['hp']
            steps=[]
            for prev,k,post in zip(f,t,f[1:]):
                q=board(prev)
                steps.append(dict(q,move=describe(prev,k),fee=paid(post)))
            traces.append(dict(a=x['a'],u=x['u'],hp=x['hp'],frames=steps))
    data=dict(o=o,entry=board(root),offered=out,frames=proof,trajectories=traces)
    log(path,data);return data
def run():
    h.setup();tick('witness',True);bank={r['id']:b for r,b in subset('reserve')}
    entries=[];edges=[];bills=[]
    with closing(h.port.Paired())as ob:
        for m in get(W/'nominations.json'):
            v=process(ob,m,bank[m['o']['id']]);o=v['o'];root=v['entry'];n=o['n']
            enemies=root['enemies'];raw=v['offered'];tags=set()
            for u in raw:
                path=u['path']
                if any(k in path for k in ['Headbutt','PommelStrike','ShrugItOff','BattleTrance','Offering']):tags.add('supply')
                if any(k in path for k in ['Inflame','DemonFormCard','StampedeCard','Pyre','SetupStrikeCard','RageCard','CrueltyCard']):tags.add('start')
                if any(k in path for k in ['Impervious','ColossusCard','BloodWall','ShrugItOff','ExpectAFight']):tags.add('guard')
                if any(k in path for k in ['Hemokinesis','Breakthrough','Offering','FranticEscape']):tags.add('direct')
                if 'Potion'in path:tags.add('potions')
                q=u['end']
                edges.append(dict(n=n,i=u['i'],path=path,fee=u['paid'],hp=q.get('hp',q.get('settled')),energy=q.get('energy'),bag=q.get('bag'),
                    top=' '.join(c[0]for c in q.get('top',[])),enemies=' '.join(str(e[1])for e in q.get('enemies',[]))))
            if len(enemies)>1:tags.add('multi')
            if any(k in ('Sandpit','SteamEruption','Doom','TimeBomb')for e in enemies for k,v0 in e[3]):tags.add('clock')
            for x,y in itertools.combinations(raw,2):
                q=x['end'];p=y['end']
                if 'hp'in q and 'hp'in p and all(q[k]==p[k]for k in ['hp','turn','block','enemies'])and q['stock']!=p['stock']:tags.add('stock_only')
            base=o['base'];other=m['best']['full']
            selected={idx:next(x['path']for x in raw if x['i']==idx)for idx in [base,other]}
            fresh=get(W/'fixed'/f'{n}.gz')
            multitime=any(x!=y and x is not None and y is not None and abs(x-y)>1.e-8 for x,y in zip(fresh['price']['blur'],fresh['price']['full']))
            entries.append(dict(n=n,id=o['id'],step=o['step'],cell=o['cell'],turn=o['turn'],enemyHP=sum(q[1]for q in enemies),alive=len(enemies),
                menu=len(raw),ok=int(m['ok']),timing=int(multitime),switch=int(other!=base),fast=selected[base],new=selected[other],tags=' '.join(sorted(tags))))
            if other!=base:
                for a in [base,other]:
                    subset0=[x for x in v['trajectories']if x['a']==a]
                    assert len(subset0)==16
                    fees=[];length=[];kills=[];wave=0;clock=0
                    for x in subset0:
                        rec=Counter()
                        for f in x['frames']:
                            rec[f['turn']-root['turn']]+=f['fee']
                            if any(e[0]not in {z[0]for z in enemies}for e in f['enemies']):wave+=1
                            if any(e[1]>=1000000 for e in f['enemies']):clock+=1
                        fees.append(rec);length.append(max(rec)+1);kills.append(int(x['hp']>0))
                    bills.append(dict(n=n,arm='fast'if a==base else'full',a=a,meanHP=st.fmean(x['hp']for x in subset0),
                        turns=st.fmean(length),atleast3=sum(t>=3 for t in length),survive=sum(kills),changed_enemy_frames=wave,sentinel_frames=clock,
                        now=st.fmean(r[0]for r in fees),next=st.fmean(r[1]for r in fees),third=st.fmean(r[2]for r in fees),later=st.fmean(sum(v for k,v in r.items()if k>=3)for r in fees)))
            if n%10==0:print(n,len(edges),len(bills),flush=True)
            tick('witness')
    table('ENTRY',entries);table('WITNESSES',edges);table('PATHS',bills)
    print(Counter(k for r in entries for k in r['tags'].split()))
if __name__=='__main__':run()
