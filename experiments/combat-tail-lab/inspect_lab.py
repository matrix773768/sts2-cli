"""Cold public-rule replay with the previously sealed service. No calls to the new solver."""
from collections import Counter
import json
import gzip
from fractions import Fraction as F
from study import OUT,cases,sha
from ledger import parse,verify,UNIT
from policyread8 import worker8,terminal,subject

def short_key(s):
    data=' '.join(map(str,s)).encode('ascii')
    seed=0
    mask=(1<<64)-1
    for i in range(0,len(data),8):
        w=int.from_bytes(data[i:i+8],'little')
        seed=((((seed<<9)&mask)|(seed>>55))^w)*0x9e3779b97f4a7c15 & mask
    return seed

def cold(u,v,x):
    n=parse(x)
    g,start=subject(v)
    _,root=x['verify'][10:12]
    counts=Counter()
    def apply(s,path):
        paid=0
        assert path and not terminal(s)
        for k,a in enumerate(path):
            assert a in u.menu(g,s)
            c,draw,turn,den,opts=u.step(g,s,a)
            counts['actions']+=1
            assert sum(w for w,t in opts)==den>0 and all(w>0 for w,t in opts)
            paid+=c
            if k+1<len(path):
                assert not turn and not draw and len(opts)==1
                s=opts[0][1]
        return paid,turn,den,opts
    seen={}
    def price(i,s):
        if i in seen:
            assert seen[i][0]==s
            return seen[i][1]
        z=n[i]
        assert z.key==short_key(s)
        c,turn,d,rows=apply(s,z.path)
        assert (c,d)==(z.fee,z.den)
        costs=0
        edges=Counter()
        by_key={n[j].key:j for j in z.edges}
        assert len(by_key)==len(z.edges)
        mass=Counter()
        toll=Counter()
        for w,y in rows:
            if terminal(y):continue
            matching=[k for k,r in enumerate(z.rules) if y[15]==r[0] and y[0]&r[1]==r[2]]
            if not matching:
                j=by_key[short_key(y)]
                edges[j]+=w
                costs+=w*price(j,y)
                continue
            k,=matching
            _,_,_,_,base,_,extra,first,next_path=z.rules[k]
            if extra and y[0]>>(8*((extra-1)//4))&255:
                assert first[-1]==0
                first=first[:-1]+bytes([extra,0])
            direct,end,units,branch=apply(y,first)
            assert direct<=base
            if next_path:
                assert end
                for _,t in branch:
                    zero,_,_,future=apply(t,next_path)
                    assert not zero and all(terminal(h)for _,h in future)
                    counts['second']+=1
            else:
                assert not direct and all(terminal(t)for _,t in branch)
            mass[k]+=w
            toll[k]+=w*direct
            counts['first']+=1
            costs+=w*direct
        assert edges==z.edges
        for k,r in enumerate(z.rules):
            assert r[3]==mass[k] and toll[k]+r[5]==r[4]*mass[k]
        ev=c+F(costs,d)
        assert F(z.lower,UNIT)<=ev<=F(z.upper,UNIT)
        seen[i]=(s,ev)
        return ev
    q=price(root,start)
    assert len(seen)==x['verify'][0]
    assert str(q)==verify(x,v['path'])['ev']
    return dict(j=v['j'],ev=str(q),nodes=len(seen),**counts)

def negative(x,initial):
    def change(key,index,delta):
        bad=x.copy()
        lines=x['witness'].copy()
        bad['witness']=lines
        for i,line in enumerate(lines):
            if line[0]!=key:continue
            cols=line.split()
            cols[index]=str(int(cols[index])+delta)
            lines[i]=' '.join(cols)
            try:verify(bad,initial)
            except (AssertionError,OverflowError,ValueError,KeyError):return
            raise AssertionError('accepted mutation')
        raise AssertionError('no witness')
    # Corrupt an upper, a support mass and a conditional reward.
    change('N',5,1)
    change('R',4,1)
    change('R',6,1)
    try:verify(x,[255])
    except AssertionError:return 4
    raise AssertionError('accepted wrong first action')

def main(label,folder,ids,level='2'):
    rows={v['j']:v for v in cases()}
    data=[]
    with worker8('end8')as u:
        for i in map(int,ids.split(',')):
            v=rows[i]
            path=OUT/folder/f'{i}-{level}.gz'
            x=json.loads(gzip.decompress(path.read_bytes()))
            ret=cold(u,v,x)
            if x['verify'][1]+x['verify'][2]:
                ret['rejects']=negative(x,v['path'])
            print(ret)
            data.append(dict(ret,pin=sha(path.read_bytes())))
    with (OUT/(label+'.json')).open('x')as f:json.dump(data,f)
if __name__=='__main__':
    import sys
    main(*sys.argv[1:])
