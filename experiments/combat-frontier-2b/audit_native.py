"""Offline reconstruction from raw records, with donor bootstrap independent of the experiment."""
from audit_study import *
def item(path):return get_gz(OUT/path)
def read_match():
    methods=['P','T','own','plain','pool','flat','shared']
    dev=item('recheck/same.gz')['cases']
    devkeys={q['r']['i']for q in dev}
    ids=[];recs={};count=0
    t=collections.Counter();state=collections.Counter();accept=collections.defaultdict(dict)
    for j in range(105):
        guard=[]
        for m in methods:
            f=f'{m}-{j}.gz'
            o=item('native/'+f);r=item('repeat/'+f)
            assert o['j']==j==r['j']and o['r']==r['r']and o['cfg']==r['cfg']and o['bin']==r['bin']
            y=o['result'];same=r['result']
            for k in ('paid','fees','won','settled','tape','drink','backend','log'):
                assert y.get(k)==same.get(k),(m,j,k)
            assert sum(y['fees'])==y['paid']and (y['settled']>0)==y['won']
            if m!='P':assert y['backend']=='native'
            entries=y.get('log',[])
            for col in entries:
                h=col[-1].get('resource')
                if h and h['status']=='changed':
                    assert not j in accept[m]
                    accept[m][j]=(col[0],h['committed'])
            recs[m,j]=y
            guard.append((o['r'],o['entry']))
            count+=len(y['tape'])
            t[m]+=y['whole']
            state[m]+=y['settled']
        assert all(x==guard[0]for x in guard)
        ids.append(guard[0][0]['i'])
        for m in methods[2:]:
            if j not in accept[m]:assert recs[m,j]['tape']==recs['T',j]['tape']
            else:
                at,w=accept[m][j]
                assert recs['T',j]['tape'][:at]+w==recs[m,j]['tape'][:at+len(w)]
    assert len(set(ids))==32 and len(devkeys)==17 and not set(ids)&devkeys
    out={}
    for m in methods:
        group=field('NATIVE-ROOMS',arm=m,group='all')
        assert_close(int(group['n'])*float(group['hp']),state[m])
        r=field('NATIVE-TIME',arm=m)
        speed=[recs[m,j]['whole']/recs['P',j]['whole']for j in range(105)]
        assert_close(t[m]*1e-6,r['wall']);assert_close(max(speed),r['worst_P'])
        assert sum(v>20 for v in speed)==int(r['over20'])
        nwin=sum(recs[m,j]['won']for j in range(105))
        ndrink=sum(recs[m,j]['drink']for j in range(105))
        assert nwin==int(group['win'])and ndrink==int(group['drink'])and len(accept[m])==int(group['accept'])
        v=[recs[m,j]['settled']-recs['T',j]['settled']for j in range(105)]
        pool=[sum(x for x,y in zip(v,ids)if y==d)for d in sorted(set(ids))]
        weights=[ids.count(d)for d in sorted(set(ids))]
        ci=resample(list(map(float,pool)),weights)
        if m!='T':
            ref=field('NATIVE-EFFECTS',arm=m,base='T')
            assert_close(sum(v)/105,ref['hp'])
            assert all(abs(ci[k]-float(ref[a]))<.20 for k,a in enumerate(('hp_lo','hp_hi')))
            assert max(v)==int(float(ref['best'])) and min(v)==int(float(ref['worst']))
        out[m]=dict(total=sum(v),independent_ci=ci,wins=nwin,drinks=ndrink,changed=len(accept[m]),over20=sum(x>20 for x in speed))
    print('paired',out['own'],flush=True)
    return ids,accept,dict(methods=out,actions=count,episodes=len(recs))
def prices(tag,ids,accept):
    ref=item('recheck/'+tag+'.gz');n=ref['n']
    store=collections.defaultdict(dict);seen=set();counter=0
    for g in ref['cases']:
        if not counter%3:safe(False)
        j=g['j']
        assert g['r']['i']==ids[j]
        effects=collections.defaultdict(list)
        for k in range(n):
            name=f"{tag}/{g['name']}-{k}.gz"
            f=OUT/'recheck'/name;z=get_gz(f);p=item('verified/'+name)
            assert p['ticket']==z['ticket']and p['sha']==digest(f)and p['source']=='frozen'
            assert p['settled']==[v['settled']for v in z['runs']]and not p['hits']
            assert p['ticket']not in seen
            seen.add(p['ticket'])
            for r,v in zip(g['paths'],z['runs'],strict=True):
                counter+=1
                assert v['tape'][:g['at']+len(r)]==g['prefix']+r
                assert sum(v['fees'])==v['paid']and (v['settled']>0)==v['won']
            for m,i in g['methods'].items():
                if tag=='final':assert accept[m][j]==(g['at'],g['paths'][i])
                effects[m].append(p['settled'][i]-p['settled'][0])
        for m,v in effects.items():
            assert j not in store[m]
            store[m][j]=mean(v)
    dt=tag.upper()+f'-{n}-EFFECTS'
    totals={m:sum(v.values())/len(ids)for m,v in store.items()}
    for m,v in totals.items():
        assert_close(v,field(dt,arm=m,base='T')['hp'])
        if tag=='final':assert set(store[m])==set(accept[m])
    assert_close(totals['own']-totals['plain'],field(dt,arm='own',base='plain')['hp'])
    return dict(groups=len(seen),plays=counter,hp=totals),seen
def run_all():
    safe()
    ids,accept,v=read_match()
    v['final'],f=prices('final',ids,accept)
    v['reject'],z=prices('reject',ids,accept)
    assert not f&z
    p=W/'review'/'challenge.json'
    if p.exists():assert read(p)==v
    else:dump(p,v)
    print(v['final'],v['reject'],now(),flush=True)
if __name__=='__main__':run_all()
