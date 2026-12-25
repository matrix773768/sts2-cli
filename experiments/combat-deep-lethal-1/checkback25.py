"""Standalone reader. Checks policy coverage, observability, public commitments, real settlements
and the independent forward reference. Never imports the reverse planner or simulation code.
"""
from space25 import *
from fractions import Fraction
import re
def explain(b,l):
    m=re.search(r'hand_idx: (\d+)',l)
    return b['hand'][int(m[1])]['kind']if m else l
def verify(r,p,v):
    name=r['case']['path'];assert v['name']==name
    a=p/'policy'/name;b=p/'actual'/name
    policy=read(a);receipt=read(b)
    assert fh(a)==receipt['frozen']==v['policy']and fh(b)==v['receipt']
    u,t=load_case(D/r['source'],r['case'])
    assert policy['visible']==u['P']['submission']['public']
    assert policy['work']==r['case']['steps']and not any(r['case']['unresolved'])
    assert t.best[:2]==(r['w'],r['hp'])and t.upper==r['w']and t.n==r['n']
    start=policy['visible']['step'];table={};rules={};ends=[];hits=[];moves=[];commits=[];tags=[]
    def score(y):return sum(i>0 for i in y),sum(y)
    assert score([z[1]for z in policy['expect']])==t.best[:2]
    assert len(receipt['actual'])==t.n
    for h,((plan,hp),proof,log)in enumerate(zip(policy['expect'],policy['trace'],receipt['actual'],strict=True)):
        rawlog=log['raw'];w=rawlog['world'];f,=w['settled']
        assert not w['por']['counts'][0] and not rawlog['result']['invalid']
        assert w['steps']==len(w['night'])==len(w['tape']) and w['tape']==[a[1]for a in f['actions']]
        assert w['night'][start]==policy['visible']and f['win']==(f['hp']>0)
        tape=w['tape'][start:];acts=f['actions'][start:];frames=w['night'][start:]
        views=[x['board']for x in frames]
        assert tape[:len(plan)]==plan==log['line']and len(proof['rows'])==len(plan)
        for j,idx in enumerate(tape):
            # The same observation stream with the same previous actions may never branch.
            k=sig([views[:j+1],tape[:j]])
            assert table.setdefault(k,idx)==idx
            if j<len(plan):
                assert proof['rows'][j]==[idx,acts[j][2],views[j]]
                assert rules.setdefault(k,idx)==idx
            elif j==len(plan):
                assert not hp and rules.setdefault(k,None)is None and proof['board']==views[j]
        last=0
        for begin,stop,key in log['events']:
            assert last==begin<stop<=len(plan)and key==sig([views[:begin+1],tape[:begin]])
            # The commitment is identical for all hypotheses still consistent with this public history.
            for z in policy['trace']:
                if len(z['rows'])>begin and z['rows'][:begin]==proof['rows'][:begin]and z['rows'][begin][2]==views[begin]:
                    assert z['rows'][begin:stop]==proof['rows'][begin:stop]
            last=stop
        assert last==len(plan)
        node=t
        for j,idx in enumerate(tape):
            if node.code is not None:break
            assert node.labels[idx]==acts[j][2]and node.turn==views[j]['round']
            if idx not in node.edges:
                assert acts[j][2]=='EndTurn'and node.turn==t.turn+1;break
            node,=[child for child in node.edges[idx]if child.mask&(1<<h)]
        assert (node.code or 0)==hp
        if hp:
            assert len(plan)==len(tape)and hp==f['hp']==proof['end']
            tags.append('now' if views[-1]['round']==t.turn and acts[-1][2]!='EndTurn'else 'boundary' if views[-1]['round']==t.turn else 'next')
        else:
            assert len(plan)<len(tape)and proof['end']is None
            tags.append('late'if f['hp']else 'death')
        ends.append(f['hp']);hits.append(hp);commits.append(len(log['events']))
        moves.append([explain(board,act[2])for board,act in zip(views,acts)][:len(plan)])
    assert policy['rules']==rules and score(hits)==t.best[:2]
    if t.upper:assert all(commits)
    return dict(level=classify(r),m=r['m'],name=name,ref=[r['w'],r['hp']],worlds=t.n,entry=r['entry'],P=r['P'],W=r['W'],
       actual=ends,hits=hits,p=str(Fraction(t.upper,t.n)),moves=moves,events=commits,types=tags,work=policy['work'],rules=len(rules))
def totals(rows):
    ans={}
    for lvl in sorted(set(r['level']for r in rows)):
        rr=[r for r in rows if r['level']==lvl]
        avg=statistics.fmean
        alltags=Counter(x for r in rr for x in r['types'])
        a=dict(n=len(rr),roots=len(set(r['name'].split('-')[0]for r in rr)),groups=len(set(r['m']for r in rr)),worlds=sum(r['worlds']for r in rr),
           hp=avg(avg(r['actual'])for r in rr),rate=avg(float(Fraction(r['p']))for r in rr),types=alltags,
           loss=avg(r['entry']-avg(r['actual'])for r in rr),commit=sum(all(r['events'])for r in rr),split=sum(max(r['events'])>1 for r in rr))
        for arm in ('P','W'):
            delta=[sum(r['actual'])-sum(r[arm]['end'])for r in rr]
            a[arm]=dict(pool=sum(r[arm]['pool']==r['ref']for r in rr),commit=sum(r[arm]['chosen'][:2]==r['ref']for r in rr),
              optimal=sum(r[arm]['optimal']for r in rr),rate=avg(r[arm]['p']/r['worlds']for r in rr),
              hp=avg(avg(r[arm]['end'])for r in rr),gain=avg(d/r['worlds']for d,r in zip(delta,rr)),up=sum(i>0 for i in delta),down=sum(i<0 for i in delta),
              saved=sum(e>0 and not b for r in rr for e,b in zip(r['actual'],r[arm]['end'])),
              lost=sum(b>0 and not e for r in rr for e,b in zip(r['actual'],r[arm]['end'])))
        ans[lvl]=a;print(lvl,a['n'],a['worlds'],a['types'],a['split'],round(a['hp'],4),a['P'],a['P']==a['W'])
    return ans
def audit(tag):
    p=D/tag;cfg=read(p/'start.json');base=D/cfg['space']
    assert fh(base/'space.json')==cfg['gate']and read(base/'space.json')['data']==fh(base/'baseline.gz')
    rows=read(base/'baseline.gz');out=[]
    for (m,v),r in zip(walk(p),rows,strict=True):
        assert r['m']==m
        out.append(verify(r,p,v))
    review=dict(reader=fh(Path(__file__)),baseline=cfg['gate'],policies=fh(p/'done.json'),rows=record(p/'results.gz',out),
       edges=sum(r['work']for r in out),n=len(out),summary=totals(out))
    record(p/'review.json',review)
if __name__=='__main__':audit(*sys.argv[1:])
