"""Cold verification of the external hard cases and paired conditional effects."""
from islands import *
from clust2 import boot
from statistics import fmean
from random import Random
def read(dst,key):
    plan=get(dst+'/spec.json')
    tags=plan['cases'][key]
    assert tags['exe']==pin(executable(tags['tag']))and tags['external']==pin(OUT/'lot'/tags.get('law',tags['tag'])/'check.exe')
    arm=list(case(key)[2]);groups=[(a,b)for a in arm for b in arm]
    seen=set()
    for i,seed in enumerate(plan['settings'][key]):
        v=get(dst+'/'+key+'/'+str(i)+'.gz')
        assert seed==v['seed']and i==v['index']and seed not in seen
        seen.add(seed)
        assert [(r['lead'],r['rest'])for r in v['ys']]==groups
        for r in v['ys']:
            z=r['steps']
            assert z[0]['path']==tags['first'][r['lead']] and r['paid']==sum(x['bill']for x in z)
            assert r['score']==sum(x['fee']for x in z)==r['paid']+(1-r['win'])*128
            assert r['win']==z[-1]['w']and all(not t['w']and t['fee']==t['bill']for t in z[:-1])
            rng=Random(seed)
            for t in z:
                assert 0<t['num']<=t['den']and t['rank']==(rng.randrange(t['den'])if t['den']>1 else 0)
        yield v
    assert len(seen)==plan['n']
def cold(key,dst):
    init,y,posts,arm=case(key)
    tag=LOCS[key][2]
    seen={};w=Counter()
    with external(tag)as io,service(tag)as h:
        for v in read(dst,key):
            guard()
            for r in v['ys']:
                s=y
                for j,t in enumerate(r['steps']):
                    which=r['lead']if j==0 else r['rest']
                    path=t['path']
                    q=tuple((s,which))
                    if not v['index']%24:
                        if q not in seen:
                            req=quote2(h,init,arm[which],0,s)
                            seen[q]=decode(req),sha(raw(req['F']))
                        val,off=seen[q]
                        assert t['offers']==off and val['j']==t['j']and val['fee']==t['fee']and val['quote']==t['price']
                        assert list(val['word'].to_bytes(val['length'],'little'))==path
                        w['verified']+=1
                    d,c,n,u,rows=io(*init['code'],*s,*path)
                    assert(d,c,n,u,rows)==tuple(t[k]for k in ['den','fee','draw','turn','rows'])
                    a,b,*z=io('ticket',t['rank'])
                    assert a==t['num']and b==t['w']and sha(raw(z))==t['after']
                    assert z[123] or not b
                    if not z[123] or b:assert j==len(r['steps'])-1
                    else:assert j<len(r['steps'])-1
                    s=tuple(z)
                    w['segments']+=1;w['nontrivial']+=int(d>1);w['steps']+=len(path);w['atoms']+=rows;w['won']+=b
                w['trials']+=1
    print(key,w,flush=True)
    return dict(case=key,decisions=len(seen),**w)
def prove(dst='isle',name='ISLES'):
    plan=get(dst+'/spec.json')
    with ThreadPoolExecutor(4)as tp:
        xs=list(tp.map(lambda key:cold(key,dst),plan['cases']))
    table(name+'-COLD.csv',xs)
def report(dst='isle',label='ISLES'):
    plan=get(dst+'/spec.json');rows=[];pairs=[]
    for key in plan['cases']:
        g=list(read(dst,key));tag=LOCS[key]
        for i,v in enumerate(g[0]['ys']):
            ys=[t['ys'][i]for t in g]
            alive=[t['paid']for t in ys if t['win']]
            r=dict(case=key,key=tag[1],at=tag[3],lead=v['lead'],rest=v['rest'],path=' '.join(map(str,v['steps'][0]['path'])),quote=v['steps'][0]['price']/1e9,
                   n=len(ys),wins=len(alive),paid=fmean(alive)if alive else'',score=fmean(t['score']for t in ys))
            rows.append(r)
            print(key,i,r['wins'],round(r['score'],3))
        main=g[0]['ys'][0]['lead']
        for title,i,j in [('lead_'+main,2,0),('lead_other',3,1),('both',3,0),('tail_'+main,1,0),('tail_other',3,2)]:
            m,n=[[r['ys'][z]for r in g]for z in (i,j)]
            common=[(x,y)for x,y in zip(m,n)if x['win']and y['win']]
            gains=[x['score']-y['score']for x,y in zip(m,n)]
            stat=boot(dict(enumerate(gains)),seed=key+title)
            pairs.append(dict(case=key,key=tag[1],contrast=title,from_lead=m[0]['lead'],from_rest=m[0]['rest'],to_lead=n[0]['lead'],to_rest=n[0]['rest'],
                  trials=len(m),saved=sum(x['win']<y['win']for x,y in zip(m,n)),lost=sum(x['win']>y['win']for x,y in zip(m,n)),
                  both_live=len(common),both_dead=sum(not x['win']and not y['win']for x,y in zip(m,n)),
                  joint_gain=fmean(x['paid']-y['paid']for x,y in common)if common else'',
                  score_gain=stat['gain'],ci025=stat['ci025'],ci975=stat['ci975'],better=stat['help'],worse=stat['hurt'],tied=stat['neutral']))
    table(label+'.csv',rows);table(label+'-EFFECT.csv',pairs)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
