"""Publish all actionable decisions before drawing a single b7 evaluation column."""
from nativecx import *
from fixedcx import locked
from collections import defaultdict
def rootsparse():
    scores=get('results/locked.gz')
    table=defaultdict(dict)
    variants={('V0',3):'same',('V4',3):'V4',('fit',3):'fit',('V4',2):'net2',('fit',4):'fit4'}
    for z in scores['sparse']:
        if z[1]!=0 or z[4]!='p' or (z[3],z[2])not in variants:continue
        table[z[0]][variants[z[3],z[2]]]=int(z[9]>1.e-8)
    return table
def choices():
    cfg=locked()
    table=rootsparse()
    items=[]
    for i,r in enumerate(roots('h')):
        key=r['key']
        recorded=get('live/trial/'+key+'.gz')
        assert recorded['r']==r
        methods=recorded['runs']
        menu=[v[0]for v in methods['same']['s']['menu']]
        pre={};post={}
        for m in cfg['methods']:
            s=methods[m]['s']
            assert menu==[a[0]for a in s['menu']]
            # The same binding sequence commits the same actions, whatever its slot.
            pre[m]=menu.index(menu[s['risk'][0][0] if s['risk'] else s['j']])
            post[m]=menu.index(menu[s['j']])
        groups={'pre':pre,'final':post}
        if key in table:
            a=source('h',key)['data']['arms']
            assert len(a)==2
            groups['sparse']={m:menu.index(a[j]['path'])for m,j in table[key].items()}
            assert len(groups['sparse'])==5
        ids=sorted(set(i for g in groups.values()if len(set(g.values()))>1 for i in g.values()))
        base=(0xdf<<56)+(cfg['domain']<<44)+(i<<28)
        items.append(dict(r=r,menu=menu,groups=groups,ids=ids,start=base,live=digest(OUT/f'live/trial/{key}.gz')))
    info('blocks',len(items),sum(bool(t['ids'])for t in items),sum(len(t['ids'])for t in items),
         save('choices.json',dict(at=now(),freeze=digest(OUT/'freeze.json'),
           estimates=digest(OUT/'receipts/locked/commit.json'),items=items)))
def dispatch(recheck,lane,total):
    cfg=locked();data=get('choices.json')
    assert data['freeze']==digest(OUT/'freeze.json')
    costs={'1Boss':7,'2Boss':9,'1Elite':4,'2Elite':5,'1Weak':1,'2Weak':2,'1Normal':2,'2Normal':3}
    load=[0.]*int(total);w=[];jobs=[]
    for a in data['items']:
        if not a['ids']:continue
        for j in ([int(sha(raw(['coldcx',a['r']['key']]))[:8],16)%16]if recheck else range(0,16,4)):
            jobs.append((a,j))
    jobs.sort(key=lambda t:-costs[t[0]['r']['cell']]*len(t[0]['ids']))
    for a,j in jobs:
        z=min(range(len(load)),key=load.__getitem__)
        load[z]+=len(a['ids'])*costs[a['r']['cell']]
        if z==int(lane):w.append((a,j))
    with conf(),closing(Client('judge1'))as host:
        for idx,(a,j)in enumerate(w):
            r=a['r'];key=r['key'];st=a['start']+(j<<12);order=a['ids']
            k=('again/'if recheck else 'judge/')+key+f'-{j:02}.gz'
            if (OUT/k).exists():continue
            opts={}
            if recheck:
                order=order[::-1];opts=dict(audit_salt=96171,diff_ss=True)
            n=1 if recheck else 4
            z=host.wide(query(r),cont_ss=order,serial_ss=st,step_d=r['idx'],roll_ss=False,n_ss=n,**opts)
            assert z.get('menu')==a['menu'] and z['ids']==order and z['start']==st,str(z)[:300]
            assert len(z['runs'])==n and all(len(col)==len(order)for col in z['runs'])
            if recheck:
                prior=get(f'judge/{key}-{4*(j//4):02}.gz')['runs'][j%4]
                assert all(b[:7]==c[:7]and c[8][0][0]==a['menu'][slot]for slot,b,c in zip(order,prior[::-1],z['runs'][0]))
            save(k,orjson.dumps(z))
            if idx%3==0 or idx+1==len(w):info('scored',key,lane,j,idx+1,len(w))
if __name__=='__main__':
    op=sys.argv[1]
    if op=='publish':choices()
    elif op in ('run','audit'):lanes(3,'lane',op)
    else:dispatch(sys.argv[2]=='audit',*sys.argv[3:])
