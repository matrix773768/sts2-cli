"""Controlled draw, redraw, top and shuffle. Traces stop at a public boundary."""
from bay import *
def items(n):
    frame=fresh(NAT)['33_8']['frame']
    a=[[c['kind'],c['level']]for c in frame['deck']if c['kind']not in ['Bash','AscendersBane','DefendIronclad']and(c['kind']!='StrikeIronclad'or c['level'])]
    seq=disjoint(n,16000)
    for prev in ('relay-end','duet'):
        assert set(seq).isdisjoint(r['seed']for r in get(prev+'/lock.json')['items'])
    return [dict(seed=k,init=True,control=dict(enc='VANTOM_BOSS',remove=[0,0],add=a,potions=['GamblersBrew']))for k in seq]
def check(tag='v50',dst='wash',n='192'):
    ready53();w=register();seq=items(int(n))
    keep(dst+'/lock.json',dict(items=seq,tag=tag,control=pin(HOME/'wash.py'),role='controlled Monster flag',
        act='If Bane in hand, discard it plus optionally one other non-Headbutt. If Headbutt is available, return Bane. Draw or end until next shuffle.'))
    rows=[]
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(seq):
            path=dst+'/'+str(i)+'.gz'
            if not (OUT/path).exists():
                f,=pr(**r);g=gate53(f);s=g.init
                row=dict(index=i,eligible=0,discard=0,head=0,choose=0,top=0,draw=0,shuffle=0,commands=0)
                steps=[];v=dict(initial=f,steps=steps,row=row,ok=False)
                def do(a):
                    nonlocal f,s
                    m=w.compare8(g,s,u,f)
                    j=m[a];prev=f
                    q=dict(a=a,s=s,choices=sorted(m),index=j,detail=f['detail'][j]);steps.append(q)
                    f,=pr(actions=[j]);q['frame']=f
                    s,c,num,d=ferryhard.visible(g,s,a,u,prev['board']['hp'],f)
                    assert s and 0<num<=d
                    q.update(num=num,den=d,paid=c)
                    row['commands']+=1
                    return w.compare8(g,s,u,f)
                try:
                    m=w.compare8(g,s,u,f)
                    if s[384]==2:
                        row['eligible']=1
                        m=do(82);m=do(121);assert s[384]==4
                        row['discard']=1
                        if i%2:
                            a=min(z for z in m if z!=81 and z!=74)
                            m=do(a)
                        m=do(81)
                        for turn in range(1,5):
                            assert f['board']['turn']==turn
                            if 37 in m and s[384]==4:
                                m=do(37);row['head']+=1
                                if 121 in m:row['choose']+=1;m=do(121)
                                assert s[26]==17 and s[384]==1
                                row['top']+=1
                                if 25 in m:
                                    m=do(25);row['draw']+=1
                                    assert s[384]==2
                            before=s[384]
                            if sum(s[1]>>(8*k)&255 for k in range(16))+int(before==1)<5:row['shuffle']+=1
                            was=s[26];m=do(0)
                            if was==17:assert s[384]==2
                            if before==2:assert s[384]==3
                    v['ok']=True
                except Exception:
                    v.update(error=traceback.format_exc()[-1200:]);print(i,v['error'],flush=True)
                save(path,v)
            v=get(path)
            assert v['ok'],i
            rows.append(v['row'])
    print({k:sum(q[k]for q in rows)for k in rows[0]if k!='index'})
    table('WASH.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
