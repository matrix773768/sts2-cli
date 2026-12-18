"""Immutable menu library. The picker cannot access historical labels, selected actions or original gold."""
from diversity import *
from array import array
def labels():
    p=D.with_name('combat-explore-0')/'results/coverage.csv'
    assert sha(p)==read(p.parent/'archive.json')['meta']['results'][p.name][1]
    with p.open(encoding='utf8') as f:
        v=[r for r in csv.DictReader(f) if r['policy']=='train' and r['unit']=='card' and r['room']=='*' and r['lv']=='*']
    strength=[r['id'] for r in v if r['strength']]
    draw=[r['id'] for r in v if r['active_draw']=='True']
    hook=[r['id'] for r in v if r['hook']=='True' and int(r['hit_after_rise'] or 0)>0]
    combos=dict(strength=[strength,'SwordBoomerang TwinStrike Whirlwind'.split()],
        exhaust=['BurningPact TrueGrit SecondWind FiendFire'.split(),'FeelNoPainCard DarkEmbraceCard AshenStrike'.split()],
        self_loss=['Bloodletting CrimsonMantle Hemokinesis Offering InfernoCard'.split(),['RuptureCard','InfernoCard']],
        draw_energy=[draw,['Bloodletting','Offering']],
        block=['Impervious ShrugItOff IronWave FlameBarrierCard SecondWind'.split(),'BarricadeCard BodySlam JuggernautCard'.split()],
        vulnerable=[['Thunderclap','Uppercut'],['ViciousCard','CrueltyCard']])
    return dict(combos=combos,native_events=dict(strength=strength,draw=draw,observed_hook=hook),origin=sha(p))
def main():
    safe()
    source=read(Z/'sources.json');native=read(Z/'build/ready.json')
    cards=native['catalog']['cards'];encode={v['token']:j for j,v in enumerate(cards)}
    labels0=labels();tags=defaultdict(list)
    for name,(a,b) in labels0['combos'].items():
        for k in sorted(set(a+b)):
            assert k+'|0|' in encode,k
            tags[k].append(name)
    labels0.update(weights=dict(value=2.4,duplicate=-.28,price=-.002,noise=.53,bonus=1.7,open_duplicate=-.14),
        families=list(labels0['combos']),arms=ARMS,seed=SEED,skip=[.10,.24],smith=.55,initial=INIT,gold=99,
        extra_shop=.38,menu_per_act=[7,10],income=[11,19],catalog=sha(Z/'build/ready.json'))
    stats=Counter();cnt=Counter();taken=Counter();ranges=defaultdict(lambda:array('Q'));origins=Counter()
    missing=Counter();bad=[];buf=io.BytesIO();idd=set()
    for ix,p in enumerate(source['parts']):
        if ix%10==0:safe()
        for j,row in enumerate(load(p)['rows']):
            uid,t,a,f,kind,opts,skip,selection,fields=row
            ty={'reward':0,'shop':1,'camp':2}[kind]
            choices=[];why=None
            for slot,(pack,price,on,sale) in enumerate(opts):
                ids=[]
                for key in pack:
                    if key not in encode:
                        missing[key]+=1;why='native_missing';continue
                    ids.append(encode[key])
                choices.append([ids,price,on,sale])
            if ty!=2 and not any(o[2] for o in opts):why='none_available'
            if ty==1 and (any(o[1]<=0 for o in opts if o[2]) or fields[4]!=None):why='shop_special'
            if ty==2 and not fields[0]:why='no_smith'
            if why:
                bad.append([ix,j,why]);continue
            if ty==0:
                stats['forced']+=1-skip;stats['bundle']+=fields[0]
                if skip and not fields[0] and len(choices)==3 and all(v[2] for v in choices):
                    names=[cards[v[0][0]]['name'] for v in choices]
                    cnt.update((a,k) for k in set(names))
                    if selection>=0:taken[a,names[selection]]+=1
            key=str(f)+'/'+str(ty)
            if (a==1 and f>16) or (a==2 and f<=16):key=str(a)+'@'+key
            ranges[key].append(buf.tell())
            buf.write(packed([uid,t,a,f,ty,choices,skip,ix,j])+b'\n')
            idd.add(uid);origins[kind]+=1
        if ix%40==0:print(ix,buf.tell(),origins,len(bad),flush=True)
    for r in cards:
        name=r['name'];r['tags']=tags.get(name,[])
        r['prior']=[(taken[a,name]+5)/(cnt[a,name]+25) if cnt[a,name] else .18 for a in (1,2)]
    blob=buf.getvalue();path=Z/'bank.ndjson'
    if path.exists():assert sha(path)==hashlib.sha256(blob).hexdigest()
    else:atomic(path,blob)
    pos=Z/'lists.json.gz'
    refs=dump(pos,{k:list(v) for k,v in ranges.items()})
    dump(Z/'exclusions.json.gz',bad)
    print(stats,len(bad),missing,flush=True)
    print(dump(Z/'bank.json',dict(rules=labels0,cards=cards,data=pin(path),lists=refs,source=pin(Z/'sources.json'),
         unsupported=Counter(v[2] for v in bad),miss=missing,stats=stats,used=origins,donors=len(idd),
         floors={k:len(v) for k,v in ranges.items()},prior=[[a,k,n,taken[a,k]] for (a,k),n in sorted(cnt.items())])))
if __name__=='__main__':main()
