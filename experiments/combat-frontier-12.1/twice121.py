"""Independent full-support audit for the two-settlement restricted policy."""
from readpay121 import *
from fractions import Fraction
import itertools
def shape(cards):return sorted([t['kind'],t['level'],t['base_cost']]for t in cards)
def audit_cell(pr,r,side,cell,d):
    sq=r['prefix']+side['side'];first=cell['first'];start=len(sq)
    assert first['damage']>=d and any(e[0]=='launch121'for e in first['events'])
    sq+=first['tape'];f=[r['step'],side['key']]
    c=cell['deck'];pile=c['bag'];support={}
    assert not any(c[q]for q in ('top','bottom','choice','hand'))
    for counts in itertools.product(*(range(n+1)for t,n in pile)):
        if sum(counts)!=5:continue
        code=orjson.dumps(shape([t for m,(t,n)in zip(counts,pile)for _ in range(m)]))
        mass=math.prod(math.comb(n,m)for m,(t,n)in zip(counts,pile))
        support[code]=support.get(code,0)+mass
    denom=math.comb(sum(n for t,n in pile),5)
    assert denom==cell['den']==sum(support.values())
    total=0;acts=set();hits=0
    for b in cell['branches']:
        m=support.pop(orjson.dumps(shape(b['d']['hand'])))
        assert m==b['mass']
        call=dict(trace=True,fork=f,fork2=[start,b['seed']])
        cur=pr(r['id'],sq,**call)
        assert cur['trail'][-1]['cuts'][0][0]==c and not cur['trail'][-1]['events']
        node=cur['nodes'][0];assert node['b']==b['d']
        allowed=[[]]
        for j,word in enumerate(node['m']):
            if j==node['masked']or not word.startswith('PlayCard'):continue
            idx=int(word.split(': ')[1].split(',')[0])
            if node['b']['hand'][idx]['kind']=='DefendIronclad':allowed.append([j])
        options=[]
        for action in allowed:
            ready=pr(r['id'],sq+action,**call)['nodes'][0]if action else node
            end=ready['m'].index('EndTurn')
            word=action+[end];raw=pr(r['id'],sq+word,**call);tail=raw['trail'][len(sq):]
            events=sum([flatten_frame(x)for x in tail[:-1]],[])
            events.extend(tail[-1]['cuts'][0][1]if tail[-1]['cuts']else tail[-1]['events'])
            assert any(e[0]=='launch121'for e in events)
            paid,heal=gross(events)
            options.append([paid,heal,word,events])
            hits+=1
        options.sort(key=lambda x:(x[0],len(x[2]),x[2]))
        assert options==[x[:4]for x in b['options']]
        total+=m*(options[0][0]+gross(first['events'])[0]);acts.add(len(options[0][2]))
    assert not support and total==cell['num']
    return Fraction(total,denom),len(acts),hits
def run():
    guard();out=[];tc=Counter()
    with closing(Probe('pr3'))as pr:
        for p in sorted((W/'double').glob('*.gz')):
            raw=read(p);r=raw['r'];cells=raw['cells']
            if not isinstance(cells[-1],dict):continue
            assert len(cells)==4
            base=read(W/'paid'/raw['origin']/p.name)
            v=checkpaid(base);z=[]
            for i,c in enumerate(cells):
                assert c['first']==base['result'][i][1]
                cost,n,count=audit_cell(pr,r,base['sides'][i//2],c,base['d'][i%2])
                z.append(cost);tc.update(options=count,adaptive=n>1,cells=1,branches=len(c['branches']))
            aa,ab,ba,bb=z
            parts=[ba-bb,aa-ba,aa-ab,ab-bb]
            front=v['pre'][0]-v['pre'][1];total=front+aa-bb
            assert total==front+sum(parts[:2])==front+sum(parts[2:])
            tc.update(complete=1,different=v['da']!=v['db'])
            out.append([r['root'],v['pre'],base['d'],list(map(str,z)),list(map(str,parts)),str(total)])
            guard(False)
    print(tc,flush=True)
    save(V/'audit/twice.gz',dict(stats=tc,roots=out))
if __name__=='__main__':run()
