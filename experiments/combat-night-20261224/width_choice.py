"""Retrospective, three-way analysis of the first different executed commitment.
No calls to policies or engines. No borrowing W if its physical trajectory already split.
A comparison is between whole policies. Attribution to a single action would be invalid.
"""
from nbase import *
from ncp import csvtext
from fixedexact import select
from switch_audit import extract
from concurrent.futures import ProcessPoolExecutor
from itertools import zip_longest
P='P';F='N256m29';M='N256m36b96';J='N384m10';WIDTH='W'
COMPARISONS=((F,M),(P,M),(P,F),(P,J),(M,J))
def join(a,b,c):
    left,an,ap=a
    right,bn,bp=b
    other,cn,cp=c
    assert an!=bn
    for j,(x,y) in enumerate(zip_longest(left,right)):
        assert x and y
        s,turn,l,lc,lu,ns,lkey=x
        t,turn2,r,rc,ru,nt,rkey=y
        assert (s,turn,lkey)==(t,turn2,rkey)
        if l==r:continue
        assert an[:s]==bn[:s]and ap[:s]==bp[:s]
        def kind(path,complete,options):
            return options[path][0]if complete else 'direct'
        before=kind(l,lc,lu);after=kind(r,rc,ru)
        cls='earlier';match='na';wide_kind='na'
        # Even a fully identical action tape may have been planned in longer
        # segments. Seek an actual decision at this step; do not infer one.
        at={e[0]:e for e in other}
        earlier=an[:s]!=cn[:s] or ap[:s]!=cp[:s]
        q=()
        if not earlier and s not in at:
            cls='inside'
        elif not earlier:
            u,turn3,q,qc,qu,nw,qkey=at[s]
            assert (u,turn3,qkey)==(s,turn,lkey)
            wide_kind=kind(q,qc,qu)
            cls='new'if q==r and wide_kind==after else 'old'if q==l and wide_kind==before else 'other'
            match='direct' if not rc else ('offered'if r in qu else 'missing')
            for pair in [(l,lc,lu),(r,rc,ru)]:
                path,yes,options=pair
                if yes and path in qu:assert options[path][:2]==qu[path][:2]
            if cls=='new':assert not rc or match=='offered'
            if cls=='old':assert not lc or l in qu
        return dict(step=s,turn=turn,alignment=cls,menu=match,original=before,revised=after,wide=wide_kind,
            same_lead=int(l[0]==r[0]),added=int(rc and r not in lu),dropped=int(lc and l not in ru),
            common_c=int(lc and rc and before==after=='C'),same_hp=int(lc and rc and lu[l][1]==ru[r][1]),
            a=list(l),b=list(r),w=[] if earlier else list(q))
    raise AssertionError('different tapes without a decision difference')
def load_one(job):
    master,index,pairs=job
    snapshots={}
    for tag,table in index.items():
        path=T/'fixed'/tag/'receipts'/master[:2]/(master+'.gz')
        digest=fh(path);n=0
        for x,ticket in select(path,table):
            rank,arm,expected,tape=table[x['key']]
            assert (rank,arm)not in snapshots
            assert (digest,rank,arm)==(expected,x['rank'],x['arm'])
            assert tape==x['tape']==sig(ticket['world']['tape'])
            snapshots[rank,arm]=extract(ticket)
            n+=1
            del ticket
        assert n==len(table)
    return [(i,a,b,join(snapshots[i,a],snapshots[i,b],snapshots[i,WIDTH]))for i,a,b in pairs]
def examine(count='3'):
    guard(1e9)
    root=T/'fixed/f5'
    certificate=read(root/'verified.json')
    assert certificate['results']==fh(root/'matrix.gz')and not certificate['unresolved']
    assert read(root/'paired/independent.json')['inputs']==fh(root/'paired/main.json')
    matrix=defaultdict(dict)
    for v in read(root/'matrix.gz'):
        assert v['full']and v['arm']not in matrix[v['rank']]
        matrix[v['rank']][v['arm']]=v
    assert sorted(matrix)==list(range(1,8193))
    audits=read(D/'FIRST-DIVERGENCE.json')
    assert audits['matrix']==certificate['results']and audits['details']==fh(root/'switches.gz')
    check={v['rank']:v for v in read(root/'switches.gz')if (v['base'],v['test'])==(F,M)}
    assert len(check)==2883
    index=defaultdict(lambda:defaultdict(dict));tasks=defaultdict(list)
    table={};same=Counter();unmatched=Counter();need=set()
    for i,group in sorted(matrix.items()):
        w=group[WIDTH]
        for a,b in COMPARISONS:
            x,y=group[a],group[b]
            assert all(x[k]==y[k]==w[k]for k in ['master','seed','entry','j','entry_hp','cell','enc','source_steps'])
            m=w['master']
            base=w['tape']==x['tape'];test=w['tape']==y['tape']
            if x['tape']==y['tape']:
                assert x['trace']==y['trace']and x['end']==y['end']and x['drink']==y['drink']and x['win']==y['win']
                same[a,b]+=1
                unmatched[a,b]+=int(not base)
                continue
            assert not (base and test)
            table[i,a,b]=dict(rank=i,master=m,base=a,test=b,cell=w['cell'],enc=w['enc'],
                saved=y['end']-x['end'],win=int(y['win'])-int(x['win']),potion=x['drink']-y['drink'],
                wide_saved=w['end']-x['end'],wide_win=int(w['win'])-int(x['win']),
                full_match='new'if test else'old'if base else'neither')
            tasks[m].append((i,a,b))
            for z in (x,y,w):index[m][z['origin_run']][z['key']]=(i,z['arm'],z['file'],z['tape'])
            need.add((i,a,b))
    jobs=[(m,dict(v),tasks[m])for m,v in sorted(index.items())]
    files=sum(len(v)for v in index.values())
    reads=sum(len(q)for v in index.values()for q in v.values())
    print(now(),'donors',len(jobs),'files',files,'records',reads,'differences',len(table),flush=True)
    with ProcessPoolExecutor(int(count))as pool:
        for j,group in enumerate(pool.map(load_one,jobs)):
            if not j%256:print(now(),j,len(jobs),len(need),flush=True);guard(5e8)
            for i,a,b,out in group:
                need.remove((i,a,b))
                row=table[i,a,b]
                if row['full_match']!='neither':assert out['alignment']!='earlier',(row,out)
                if (a,b)==(F,M):
                    u=check.pop(i)
                    assert (u['segment'],u['turn'],u['path_base'],u['path_test'],u['hp'])==(out['step'],out['turn'],out['a'],out['b'],row['saved'])
                row.update(out)
    assert not need and not check
    sections=defaultdict(list)
    for item in table.values():
        a,b=item['base'],item['test'];k=item['alignment']
        keys=['all','first/'+k,'tape/'+item['full_match'],'menu/'+item['menu'],'room/'+item['cell']+'/'+k]
        if item['same_lead']:keys.append('late/'+k)
        if item['added']:keys.append('added/'+k)
        if item['dropped']:keys.append('lost/'+k)
        if item['common_c']:keys.append('C/'+k)
        if item['common_c']and item['same_hp']:keys.append('sameHP/'+k)
        if item['full_match']=='neither':keys.append('neither/'+k)
        for key in keys:sections[a,b,key].append(item)
    out=[]
    for (a,b,key),g in sorted(sections.items()):
        def add(k):return sum(r[k]for r in g)
        r=dict(base=a,test=b,group=key,n=len(g),worlds=len({row['master']for row in g}),saved=add('saved'),vs_all=add('saved')/8192,
            high=sum(s['saved']>0 for s in g),low=sum(s['saved']<0 for s in g),rescue=sum(s['win']>0 for s in g),
            loss=sum(s['win']<0 for s in g),potion=add('potion'),wide_saved=add('wide_saved'),wide_win=add('wide_win'),
            same_lead=add('same_lead'),added=add('added'),dropped=add('dropped'),all_tape=sum(x['full_match']=='new'for x in g))
        if key=='all':
            assert r['n']+same[a,b]==8192
            for key2,field in [('saved','end'),('potion','drink'),('win','win')]:
                assert add(key2)==sum(z[b][field]-z[a][field]for z in matrix.values())*(-1 if key2=='potion'else 1)
        if key=='all'or key.startswith('first/'):print(a,b,key,r['n'],r['saved'],r['rescue'],r['loss'],r['potion'],flush=True)
        out.append(r)
    cases=[]
    for a,b in COMPARISONS:
        for k in ['old','new','other','earlier','inside']:
            values=sections[a,b,'first/'+k]
            for q in [-1,1]:
                cases.extend(sorted((v for v in values if q*v['saved']<0),key=lambda x:(q*x['saved'],x['rank']))[:3])
    products={name:put(D/(name+'.csv'),csvtext(rows))for name,rows in [('WIDTH-CHOICE',out),('WIDTH-CHOICE-CASES',cases)]}
    print(put(D/'WIDTH-CHOICE.json',dict(inputs=certificate['results'],ref=audits['details'],script=fh(Path(__file__)),
        crosscheck=fh(H/'switch_audit.py'),files=files,records=reads,donors=len(jobs),all_rows=sig(list(table.values())),outputs=products,
        counts=[[a,b,same[a,b],unmatched[a,b]]for a,b in COMPARISONS],
        scope='Post hoc f5 first commitment. Only same physical prefix, legal count, turn and segment start. Earlier W split and no new decision at the step are separate. No single-intervention causal inference. Counts are unchanged tapes, then subset with W different.')))
if __name__=='__main__':examine(*sys.argv[1:])
