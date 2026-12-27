"""Independent exact replay of conditional spending, using only serialized witnesses."""
from dataclasses import dataclass
from fractions import Fraction as F
from collections import defaultdict
from math import ceil
UNIT=10**9
@dataclass
class Vertex:
    tag:int
    key:int
    lower:int
    upper:int
    raw:int
    fee:int
    den:int
    net:int
    gross:int
    path:bytes
    edges:dict
    rules:list
    bank:int

def parse(v):
    nodes={}
    it=iter(v['witness'])
    for line in it:
        fields=line.split()
        assert fields[0]=='N'
        i,tag,key,l,u,h,c,d,t,w,n,path,ne,nr,*rows=map(int,fields[1:])
        assert i not in nodes and 0<d and 0<=l<=u<=h and 0<=t<=w and c>=0 and 1<=tag<=3 and n>0
        bank=rows.pop() if v['cfg'][3]>=3 else 0
        edges=dict(zip(rows[::2],rows[1::2],strict=True))
        assert len(edges)==ne and all(j in nodes and j<i and k>0 for j,k in edges.items())
        rules=[]
        for _ in range(nr):
            p=next(it).split()
            assert p[0]=='R'
            phase,mask,held,count,base,refund,bonus,a,b,e,f=map(int,p[1:])
            assert mask&held==held and count>0 and a>0 and 0<=refund<=base*count
            assert (not refund or bonus) and (e or not base)
            rules.append((phase,mask,held,count,base,refund,bonus,b.to_bytes(a,'little'),f.to_bytes(e,'little')))
        assert w==sum(r[3]*r[4] for r in rules) and w-t==sum(r[5] for r in rules)
        assert sum(edges.values())+sum(r[3]for r in rules)<=d
        if v['cfg'][3]>=3:
            assert bank>=0 and bank*d>=t*UNIT+sum(nodes[j].bank*k for j,k in edges.items())
        nodes[i]=Vertex(tag,key,l,u,h,c,d,t,w,path.to_bytes(n,'little'),edges,rules,bank)
    assert len(nodes)==v['verify'][9]
    return nodes

def verify(v,initial):
    nodes=parse(v)
    old,last=v['verify'][10:12]
    if v['cfg'][3]>=3:
        assert nodes[old].bank==nodes[last].bank==UNIT//2
    assert nodes[last].path==nodes[old].path==bytes(initial)
    assert nodes[old].key==nodes[last].key and nodes[old].lower==nodes[last].lower==v['lower'][0]
    assert v['plan'][-2:]==[nodes[old].raw,nodes[old].upper]
    assert v['repair'][4:6]==[nodes[last].raw,nodes[last].upper]
    prev=nodes[old].upper
    trial=0
    edits=v['repair'][9:]
    assert len(edits)==4*(v['repair'][1]+v['repair'][3])
    for off in range(0,len(edits),4):
        at,kind,before,after=edits[off:off+4]
        assert before==prev and after<=before and kind in (0,1) and trial<at<=v['cfg'][2]
        assert prev>v['lower'][0]+2*UNIT
        prev,trial=after,at
    assert prev==nodes[last].upper
    actual={};charge={};width={};coarse={};stop={}
    for i,z in nodes.items():
        def backup(which,fee):
            return z.fee+(F(fee)+sum(k*which[j]for j,k in z.edges.items()))/z.den
        actual[i]=backup(actual,z.net)
        coarse[i]=backup(coarse,z.gross)
        assert F(z.lower,UNIT)<=actual[i]<=F(z.upper,UNIT) and actual[i]<=coarse[i]<=F(z.raw,UNIT)
        for field,toll in [('upper',z.net),('raw',z.gross)]:
            num=toll*UNIT+sum(k*getattr(nodes[j],field)for j,k in z.edges.items())
            assert getattr(z,field)==z.fee*UNIT+ceil(F(num,z.den))
        # Contract a proved ending into its actual conditional expected cost.
        charge[i]=z.fee+F(z.net,z.den)+F(sum(k*nodes[j].lower for j,k in z.edges.items()),UNIT*z.den)-F(z.lower,UNIT)
        width[i]=F(z.upper-z.lower,UNIT)
        assert 0<=charge[i]<=width[i]
        assert charge[i]+sum((width[j]*k for j,k in z.edges.items()),F())/z.den<=width[i]
        assert charge[i]+sum(((actual[j]-F(nodes[j].lower,UNIT))*k for j,k in z.edges.items()),F())/z.den==actual[i]-F(z.lower,UNIT)
        stop[i]=F(sum(r[3]for r in z.rules),z.den)
    for bit,root in [(1,old),(2,last)]:
        mass=defaultdict(F,{root:F(1)})
        # Probability of first arriving at a state needing >2 HP of
        # conditional allowance, without adding overlapping descendants.
        safe=defaultdict(F,{root:F(1)})
        cross=F()
        for i in reversed(nodes):
            z=nodes[i]
            assert bool(mass[i])==bool(z.tag&bit)
            if not mass[i]:continue
            if width[i]>2:
                cross+=safe[i];safe[i]=F()
            for j,k in z.edges.items():
                w=F(k,z.den)
                mass[j]+=mass[i]*w
                safe[j]+=safe[i]*w
        total=sum(mass[i]*charge[i]for i in nodes)
        hit=sum(mass[i]*stop[i]for i in nodes)
        assert 0<=hit<=1 and 0<=cross<=1
        assert total==actual[root]-F(nodes[root].lower,UNIT)
        if bit==2:
            live=[i for i in nodes if mass[i]>0]
            assert len(live)==v['verify'][0]
            assert sum(len(nodes[i].rules)for i in live)==sum(v['verify'][1:3])
    tail_spend=sum(mass[i]*F(nodes[i].net,nodes[i].den)for i in live)
    if v['cfg'][3]>=3:assert 0<=tail_spend<=F(1,2)
    return dict(initial_ev=str(actual[old]),ev=str(actual[last]),raw_ev=str(coarse[last]),
                tail_spend=str(tail_spend),max_bank=str(F(max(nodes[i].bank for i in live),UNIT)),
                budget=str(total),macro_mass=str(hit),max_local=str(max(width[i]for i in live)),
                over_two_mass=str(cross),local_excess=sum(width[i]>2 for i in live),
                max_charge=str(max(charge[i]for i in live)),root_charge=str(charge[last]),
                explicit_visits=str(sum(mass.values())),roundoff=str(F(nodes[last].upper,UNIT)-actual[last]))
