"""Cross-check sealed inputs, replay products, accounting, exclusion and all table keys."""
from freeze2 import buildcheck,parents
from init2 import reserve
from analyse2 import *
def pools():
    t=opening2()
    avoid=reserve()
    expected=t['domains_and_exclusions']['counts']
    sizes={};seen=set()
    for key,n in expected.items():
        ss=domain(key)
        assert len(ss)==len(set(ss))==n
        assert ss==sorted(ss,key=lambda m:sha(f'cm2/{key}/{m}'.encode()))
        for s in ss:
            assert 950000<=s<1000000
            for a in [s]+[s*2048+offset+i for i in (0,4,7,19)for offset in (0,128)]:
                k=identity(a);b=int(k['master'])
                assert b%(2**32)==k['low32']
                for v in (a,b,b%(2**32)):
                    assert v not in seen and v not in avoid
                    seen.add(v)
        sizes[key]=len(ss)
    for name,stem in [('primary','grid'),('battle','battle')]:
        trace=read(Z2/f'screen-{name}.gz')
        assert [row[0]for row in trace]==domain(name)[:len(trace)]
        quota=Counter();plan=[]
        for s,i,hp,ok in trace:
            pair=tuple(hp+[0]*(2-len(hp)));key=i,pair
            assert pair in math1.HP[i] and ok==(quota[key]*len(math1.HP[i])<120)
            if ok:quota[key]+=1;plan.append(dict(master=s,enc=i,hp=hp))
        assert len(quota)==34 and all(v*len(math1.HP[i])==120 for (i,_),v in quota.items())
        plan.sort(key=lambda p:sha(('cm2/order/'+name+'/'+str(p['master'])).encode()))
        assert len(plan)==480 and plan==read(Z2/(stem+'.json'))
        sizes['screen_'+name]=len(trace)
    print('domains',sizes,len(seen),len(avoid),flush=True)
    return dict(counts=sizes,aliases=len(seen),excluded=len(avoid))
def real():
    grant=access.load_dev();allrows=read(Z2/'inventory.gz')
    assert len(allrows)==len(grant)==len(set(r['entry']for r in allrows))==8192
    for r in allrows:access.require_dev(grant,r['entry'],r['world_key'])
    panel=read(Z2/'selected.gz')
    assert [x['entry']for x in panel]==sum((read(M/'samples.json')[k]for k in ['build','probe']),[])
    assert len(set(r['world_key']for r in panel))==len(panel)==768
    assert len(set(r['world_key']for r in allrows))==2401
    table=[]
    for name,rr in [('inventory',allrows),('selected',panel)]:
        for part in ('all','build','probe'):
            for room in ('all','Weak','Normal'):
                sub=[r for r in rr if part in ('all',r['part'])and room in ('all',r['room'])]
                def covered(z):return sum(r[z]['admit']for r in sub)
                def dis(z):return len({r['world_key']for r in sub if r[z]['admit']})
                assert all(r['new']['admit']>=r['old']['admit'] for r in sub)
                table.append(dict(scope=name,part=part,room=room,n=len(sub),before=covered('old'),after=covered('new'),donors=len(set(r['world_key']for r in sub)),old_donors=dis('old'),new_donors=dis('new')))
    sheet2(D2/'STATIC.csv',table)
    codes=Counter(x for r in allrows for x in r['new']['missing'])
    sheet2(D2/'DENIALS.csv',[dict(reason=k,entries=v)for k,v in codes.most_common()])
    sheet2(D2/'PANEL.csv',[dict(id='p%03d'%j,part=r['part'],room=r['room'],enc=r['enc'],old=r['old']['admit'],admit=r['new']['admit'],missing='|'.join(r['new']['missing']))for j,r in enumerate(panel)])
    return [table[i]for i in (0,9)]
def readcsv(file):
    with (D2/(file+'.csv')).open(encoding='utf8')as fp:return list(csv.DictReader(fp))
def check_csv():
    d=inputs2()
    by={(k,v['id']):v for k,z in d.items()for v in z}
    logged=set();good=Counter()
    for x in readcsv('BATTLES'):
        k=x['cohort'],x['id'];a=x['arm'];row=by[k]
        assert (k,a)not in logged;logged.add((k,a))
        assert not row['fail']
        if a not in row['ok']:
            assert (k[0]=='war'and a=='g6'and row['cell']==3 and x['status']=='n/a')or(not row['admit']and x['status']=='refused')
            continue
        assert x['status']=='ok'
        for f in ('loss','dead','cpu','wall','steps','potions','tape'):assert str(int(row['ok'][a][f])if f!='tape'else row['ok'][a][f])==x[f]
        good[k[0]]+=1
    assert good==dict(war=4320,cross=256,panel=564)
    assert len(logged)==960*5+768*4+128*2
    dif=set()
    for r in readcsv('FORKS'):
        ident=r['scope'],r['id'];a,b=r['base'],r['other']
        k=ident,a,b;assert k not in dif;dif.add(k)
        left,right=[by[ident]['ok'][n]for n in (a,b)]
        assert left['tape']!=right['tape']and min(left['steps'],right['steps'])>int(r['first_step'])>=0
        assert int(r['loss0'])==left['loss'] and int(r['loss1'])==right['loss']
        if a in ('w','c')and b in ('c','plus'):assert r['depth0']!=r['depth1']
    for r in readcsv('PAIRED'):
        scope=r['scope']
        if scope not in d:continue
        first,last=r['base'],r['candidate']
        assert int(r['paths_changed'])==sum(1 for k,a,b in dif if k[0]==scope and a==first and b==last)
        xx=[(v['ok'][first],v['ok'][last])for v in d[scope]if first in v['ok']and last in v['ok']]
        assert sum(a['loss']-b['loss']for a,b in xx)==int(r['delta'])
        assert sum(a['dead']<b['dead']for a,b in xx)==int(r['lost'])
    return dict(completed=good,distinct_first_forks=len(dif),fan=sum(v.get('fan',0)for v in d['cross']))
def check_roots():
    for name in ('plan','results'):assert hashfile(Z2/(name+'.csv'))==hashfile(D2/(name.upper()+'.csv'))
    both=math2.audit(readcsv('PLAN'),readcsv('RESULTS'),120)
    assert both==read(Z2/'main.json')['summary']
    rows=readcsv('ROOT-TIME');assert len(rows)==3840
    pair={(x['master'],x['cell'],x['order']):x for x in rows};assert len(pair)==3840
    for p in read(Z2/'grid.json'):
        for cell in CELLS:
            a,b=(pair[str(p['master']),cell,o]for o in ('first','reverse'))
            assert a['value']==b['value']and a['action']==b['action']
            for tag in ('w0','c'):
                for k in ('nodes','edges','leaves','memo','hits'):assert a[tag+'_'+k]==b[tag+'_'+k]
    return dict(records=len(rows),timed_quotes=4*len(rows),by_arm=2*len(rows))
def main():
    f=unlock();assert buildcheck()==f['source_and_binary_sha256']['programs']
    assert parents()==f['source_and_binary_sha256']['parents']
    for k,n in [('grid.json','plan_sha256'),('battle.json','battle_plan_sha256'),('order.json','order_sha256'),('selected.gz','transfer_sha256'),('inventory.gz','inventory')]:
        assert hashfile(Z2/k)==f[n]
    meta={}
    for p in sorted(Z2.rglob('done.json')):
        stage=p.parent.relative_to(Z2).as_posix();v=verified(stage)
        meta[stage]=dict(sha256=hashfile(p),count=len(v['files']),**{k:b for k,b in v.items()if k!='files'})
    assert set(meta)=={'first','reverse','audit','war/main','phys/main','check-war','transfer','reference','cross','check-extra','war/pace',*('war/pace'+str(i) for i in range(2,6))}
    assert not list(Z2.rglob('*.part'))and all(q['differences']==[]for q in (read(p)for p in(Z2/'pilot').glob('*.gz')))
    assert read(Z2/'qa/timing-w.gz')==read(Z2/'qa/timing-fast.gz')
    assert not read(Z2/'qa/forks.json')['same_depth']
    for i in [0,1]:
        a=read(Z2/f'qa/root{i}.json');assert a['answer']['lo']==a['answer']['up']==a['ref']['v']['0.70.0'][0]
    r=dict(lock=hashfile(Z2/'freeze.json'),initial=hashfile(Z2/'open.json'),stages=meta,roots=check_roots(),real=real(),war=check_csv(),space=pools(),
         interrupted_reader=dict(published_shards=0,at='2026-12-26T13:27:55+08:00',observed_disk=34682195968,ram_available=51998720,stage='cold war after primary and both physical batches',
              reason='Six redundant nested expansions of all eight P logs. Cancelled. One streamed reader. Second attempt failed before publication due to slash key. Fixed reader only. No new policy runs.',stream_peak=514273280),
         at=now(),available=safe(),ram=ram(),reviewPeak=meter()[1])
    print(r['real'],r['war'],r['at'],r['available'])
    print(save('review-final.json',r),save(D2/'REVIEW.json',r))
if __name__=='__main__':main()
