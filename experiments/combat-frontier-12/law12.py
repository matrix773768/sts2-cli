"""Independent reads of raw public nodes. Does not import the labeling engine."""
from lab12 import *
from questions12 import Q,queries
import re
def valid(e):
    return e and 0<e['hp']<10**6
def pressure(b):
    return sum(math.prod(e['attack']) for e in b['enemies'] if valid(e) and e['attack'])
def action(b,x):
    return b['hand'][int(re.search('hand_idx: ([0-9]+)',x)[1])]['kind'] if x.startswith('PlayCard')else None
def states(tree):
    for j,x in enumerate(tree):
        if 'b' not in x and x.get('end',0)<=0:continue
        if 'b' in x and x['b']['choice']:continue
        cursor=x;cost=0;acts=[];used=[]
        while 'p' in cursor:
            cost+=sum(max(0,line[1]-line[2])for line in cursor.get('events',[])if line[0]=='rep9d_hp')
            i=cursor['a'];acts.append(i);cursor=tree[cursor['p']]
            assert cursor['masked']!=i
            card=action(cursor['b'],cursor['m'][i])
            if card:used.append(card)
        b=x.get('b');can=set()
        if b:can={action(b,m) for i,m in enumerate(x['m'])if i!=x['masked']}
        yield j,b,acts[::-1],used[::-1],cost,can
def enumerate_answers(tree,qs):
    root=tree[0]['b'];es=root['enemies'];before=dict(root['powers'])
    table=[{} for q in qs]
    for i,b,path,plays,paid,legal in states(tree):
        for q,out in zip(qs,table):
            t=q.target
            if t>=len(es) or not valid(es[t]) or len(plays)>q.depth:continue
            if not b:
                if q.op in ('kill','pressure'):out[i]=int(q.op=='kill')
                continue
            other=b['enemies'][t]if t<len(b['enemies']) else None
            delta=None
            if other and other['kind']==es[t]['kind'] and other['hp']<10**6:
                delta=es[t]['hp']-max(0,other['hp'])
            if q.family==5:
                if delta==es[t]['hp']:out[i]=1 if q.op=='kill'else pressure(b)
                continue
            if b['energy']<q.reserve or b['block']<q.block:continue
            if q.damage and (delta is None or delta<q.damage):continue
            if any(q.forbid>>a&1 and k in plays for a,k in enumerate(['StrikeIronclad','DefendIronclad'])):continue
            v=b['block']
            if q.family==3:
                present={'access':[c['kind']for c in b['hand']],'pay':legal,'payBoth':legal,'use':plays,'toTop':[c['kind']for c in b['top'][:1]]}
                if q.subject not in present[q.op]:continue
                v=1
            if q.family==6:
                v=dict(b['powers']).get(q.subject,0)
                if q.op=='grow':v-=before.get(q.subject,0)
                if v<=0:continue
            if q.op=='maxDamage':
                if delta is None:continue
                v=max(0,delta)
            if q.op=='minPaid':v=paid
            out[i]=v
    return table
def verify(tree,qs,rows,trunc):
    for q,r,paths in zip(qs,rows,enumerate_answers(tree,qs),strict=True):
        assert set(r['hits'])==set(paths)
        bound=min if q.op in ('minPaid','pressure')else max
        assert r['value']==bound(paths.values(),default=None)==paths.get(r['best'])
        es=tree[0]['b']['enemies']
        expected='absent'
        if q.target<len(es) and valid(es[q.target]):
            expected=(('unknown','lower_or_upper') if trunc else ('impossible','solved'))[bool(paths)]
        assert r['status']==expected
def dev():
    ref={r['root']:r for r in read(W/'labels/dev.gz')}
    covers=defaultdict(Counter);stats=Counter();samples={}
    def check(k,pre,n,qs,l,t):
        verify(n,qs,l,t)
        stats.update(roots=1,queries=len(qs),edges=len(n)-1)
        for j,(q,r) in enumerate(zip(qs,l)):
            name=str(j)+'_'+q.op
            covers[name][r['status']]+=1
            if r['status']in ('solved','impossible'):
                samples.setdefault((name,r['value']),(k,pre,j,r['best']))
        for j,x in enumerate(n):
            if 'stop'in x:stats[x['stop']]+=1
    for f in sorted((W/'natural/dev').glob('*')):
        v=read(f)
        for r in v['records']:
            n=r['nodes'];q=queries(r['c']);a=ref[sig(n[0]['b'])]['rows']
            check(v['id'],v['tape'][:r['start']],n,q,a,r['trunc'])
    for f in sorted((W/'mechanism/dev').glob('*')):
        v=read(f);check(v['id'],v['prefix'],v['nodes'],list(map(lambda q:Q(*q),v['qs'])),v['ans'],v['trunc'])
    print(stats)
    for key in sorted(covers):print(key,list(covers[key].items()))
    save(W/'review/law.gz',dict(stats=stats,coverage=covers,pairs=[[k,v]for k,v in samples.items()]))
if __name__=='__main__':dev()
